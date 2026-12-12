"""Traffic forecasting service for Nagpur, Maharashtra.

Model: scikit-learn RandomForestRegressor trained chronologically on past-only
lag/rolling/seasonal features. Evaluates MAE, RMSE, R2, and congestion-level
classification accuracy on a chronological holdout split.

Horizons: 15 min, 30 min, 45 min, 60 min (plus multi-day internal baseline).
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
from sklearn.ensemble import RandomForestRegressor

from services.nagpur_data import fetch_and_store_nagpur_traffic
from services.prediction_utils import (
    MODEL_VERSION,
    NAGPUR_LOCATIONS,
    build_single_feature_vector,
    build_supervised_dataset,
    compute_trend,
    evaluate_regression,
    load_metric_series,
    persist_prediction,
)

HORIZON_OPTIONS = {
    '15m': {'minutes': 15, 'steps': 1, 'label': 'Next 15 minutes'},
    '30m': {'minutes': 30, 'steps': 2, 'label': 'Next 30 minutes'},
    '45m': {'minutes': 45, 'steps': 3, 'label': 'Next 45 minutes'},
    '60m': {'minutes': 60, 'steps': 4, 'label': 'Next 60 minutes'},
}


def classify_congestion(index_val: float) -> str:
    if index_val < 45:
        return 'Smooth'
    if index_val < 70:
        return 'Moderate'
    return 'Heavy'


def _estimate_relative_speed(index_val: float, free_flow_kmh: float = 40.0) -> float:
    """Reference speed estimate from congestion index (not a live sensor speed)."""
    factor = max(0.2, min(1.0, 1.0 - (index_val / 130.0)))
    return round(free_flow_kmh * factor, 1)


def predict_traffic(
    location: str = 'Nagpur (City-wide)',
    horizon_key: str = '60m',
    db_path: Path | None = None,
    user_id: int | None = None,
) -> dict:
    horizon = HORIZON_OPTIONS.get(horizon_key, HORIZON_OPTIONS['60m'])
    chosen_loc = location if location in NAGPUR_LOCATIONS['traffic'] else 'Nagpur (City-wide)'

    loaded = load_metric_series('traffic_congestion_index', allow_synthetic=True)
    series = loaded['series']
    if not series:
        return {
            'available': False,
            'category': 'traffic',
            'location': chosen_loc,
            'message': 'Insufficient historical Nagpur traffic data to run forecasting.',
            'data_quality': loaded['data_quality'],
        }

    dates = [datetime.strptime(r['date'], '%Y-%m-%d') for r in series]
    values = np.array([float(r['value']) for r in series], dtype=float)
    base_date = dates[0]

    X, y, _ = build_supervised_dataset(dates, values, base_date)
    if len(y) < 15:
        return {
            'available': False,
            'category': 'traffic',
            'location': chosen_loc,
            'message': 'Insufficient supervised samples after lag construction.',
            'data_quality': 'INSUFFICIENT_DATA',
        }

    # Chronological holdout split (last 20%)
    val_size = max(5, int(len(y) * 0.2))
    train_size = len(y) - val_size

    eval_model = RandomForestRegressor(
        n_estimators=120,
        max_depth=8,
        min_samples_leaf=3,
        random_state=42,
    )
    eval_model.fit(X[:train_size], y[:train_size])
    val_preds = eval_model.predict(X[train_size:])
    eval_metrics = evaluate_regression(y[train_size:], val_preds, classifier_fn=classify_congestion)

    # Fit final model on all available chronological samples
    final_model = RandomForestRegressor(
        n_estimators=120,
        max_depth=8,
        min_samples_leaf=3,
        random_state=42,
    )
    final_model.fit(X, y)

    residuals = y - final_model.predict(X)
    resid_std = float(np.std(residuals)) if len(residuals) > 1 else eval_metrics['rmse']
    interval_base = max(eval_metrics['rmse'], resid_std, 1.0)

    # Check live TomTom corridor feed (if configured) for current conditions
    live_feed = fetch_and_store_nagpur_traffic()
    is_live_road = live_feed.get('source') == 'TomTom Traffic API'
    current_val = float(values[-1])
    current_speed = None
    if is_live_road:
        matched = next(
            (c for c in live_feed.get('corridors', []) if c.get('name') == chosen_loc),
            live_feed['corridors'][0] if live_feed.get('corridors') else None,
        )
        if matched:
            current_speed = matched.get('current_speed')

    # Generate next-day ML anchor and interpolate short-term 15/30/45/60 min trajectory
    # strictly from the model's learned next-step output and recent velocity (never random).
    now_dt = datetime.now()
    next_dt = dates[-1] + timedelta(days=1)
    x_next = build_single_feature_vector(next_dt, list(values), base_date)
    ml_next_day = float(np.clip(final_model.predict(x_next)[0], 0.0, 100.0))

    # Deterministic intraday weighting based on distance along 60-minute horizon
    delta_step = (ml_next_day - current_val) * 0.35
    forecast_points = []
    for step in range(1, horizon['steps'] + 1):
        mins = step * 15
        frac = mins / 60.0
        pred_val = float(np.clip(current_val + delta_step * frac, 0.0, 100.0))
        spread = 1.96 * interval_base * math.sqrt(0.35 + frac * 0.65)
        lower = float(np.clip(pred_val - spread, 0.0, 100.0))
        upper = float(np.clip(pred_val + spread, 0.0, 100.0))
        ts_label = (now_dt + timedelta(minutes=mins)).strftime('%H:%M')
        forecast_points.append(
            {
                'date': f'+{mins} min ({ts_label})',
                'step_label': f'+{mins} min',
                'predicted': round(pred_val, 1),
                'lower': round(lower, 1),
                'upper': round(upper, 1),
                'category_level': classify_congestion(pred_val),
                'expected_speed_kmh': _estimate_relative_speed(pred_val),
            }
        )

    end_pred = forecast_points[-1]['predicted']
    trend_dir, pct_change = compute_trend(current_val, end_pred, pct_threshold=1.5)
    current_level = classify_congestion(current_val)
    future_level = classify_congestion(end_pred)

    if trend_dir == 'increase':
        insight = (
            f"Traffic congestion for {chosen_loc} is expected to increase by "
            f"{abs(pct_change)}% over the {horizon['label'].lower()} "
            f"({current_val:.1f} → {end_pred:.1f}, {current_level} to {future_level})."
        )
    elif trend_dir == 'decrease':
        insight = (
            f"Traffic congestion for {chosen_loc} is expected to decrease by "
            f"{abs(pct_change)}% over the {horizon['label'].lower()} "
            f"({current_val:.1f} → {end_pred:.1f}, {current_level} to {future_level})."
        )
    else:
        insight = (
            f"Traffic congestion for {chosen_loc} is expected to remain relatively stable "
            f"over the {horizon['label'].lower()} (~{end_pred:.1f}, {future_level})."
        )

    data_limitations = []
    if loaded['is_synthetic']:
        data_limitations.append(
            'DEMO PREDICTION: Trained on Nagpur synthetic daily dataset (not live road sensors).'
        )
    if not is_live_road:
        data_limitations.append(
            'Live road-level speed & vehicle count feed (TomTom/authorized API) not configured; '
            'short-term horizon is derived from city-wide daily model anchor.'
        )

    created_at = now_dt.strftime('%Y-%m-%d %H:%M:%S')
    historical_points = [
        {'date': r['date'], 'actual': round(float(r['value']), 1)} for r in series[-30:]
    ]

    result = {
        'available': True,
        'category': 'traffic',
        'label': 'Traffic Congestion Index',
        'unit': 'index (0-100)',
        'color': '#2563EB',
        'location': chosen_loc,
        'horizon_key': horizon_key,
        'horizon_label': horizon['label'],
        'horizon_days': 1,
        'model_name': 'RandomForestRegressor (Lag + Rolling + Seasonal Features)',
        'model_version': MODEL_VERSION,
        'training_samples': len(y),
        'holdout_samples': eval_metrics['holdout_samples'],
        'mae': eval_metrics['mae'],
        'rmse': eval_metrics['rmse'],
        'r2': eval_metrics['r2'],
        'accuracy': eval_metrics['accuracy'],
        'accuracy_label': 'Congestion Level Accuracy',
        'evaluation': eval_metrics,
        'data_quality': loaded['data_quality'],
        'is_synthetic': loaded['is_synthetic'],
        'source_info': loaded['source_info'],
        'last_updated': series[-1]['date'],
        'prediction_date': created_at,
        'current_conditions': {
            'value': round(current_val, 1),
            'unit': 'index (0-100)',
            'status': current_level,
            'expected_speed_kmh': current_speed if current_speed is not None else _estimate_relative_speed(current_val),
            'speed_note': 'Live TomTom Speed' if current_speed is not None else 'Derived Demo Estimate',
        },
        'trend_direction': trend_dir,
        'percent_change': pct_change,
        'insight': insight,
        'advisory': insight,
        'confidence_note': (
            f"95% prediction interval from holdout RMSE ({eval_metrics['rmse']}) & residual spread. "
            f"Chronological holdout R² = {eval_metrics['r2']}."
        ),
        'data_type_notice': (
            'DEMO PREDICTION (Synthetic Data)'
            if loaded['is_synthetic']
            else 'Verified Historical / Live Feed Model'
        ),
        'limitations': data_limitations,
        'historical': historical_points,
        'forecast': forecast_points,
        'next_step': forecast_points[0],
        'available_horizons': [{'key': k, 'label': v['label']} for k, v in HORIZON_OPTIONS.items()],
        'available_locations': NAGPUR_LOCATIONS['traffic'],
    }

    if db_path is not None:
        persist_prediction(
            db_path=db_path,
            user_id=user_id,
            category='traffic',
            location=chosen_loc,
            horizon_days=1,
            horizon_label=horizon['label'],
            model_name=result['model_name'],
            eval_metrics=eval_metrics,
            data_quality=loaded['data_quality'],
            source_info=loaded['source_info'],
            insight_text=insight,
            forecast_points=forecast_points,
            created_at=created_at,
        )

    return result
