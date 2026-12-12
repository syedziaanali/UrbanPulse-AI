"""Water usage & demand forecasting service for Nagpur, Maharashtra.

Model: scikit-learn ExtraTreesRegressor trained chronologically on past-only
lag/rolling/seasonal features. Evaluates MAE, RMSE, and R2 on a chronological
holdout split.

Horizons: 1h, 6h, 12h, 24h, 7d.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
from sklearn.ensemble import ExtraTreesRegressor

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
    '1h': {'type': 'hourly', 'hours': 1, 'steps': [1], 'label': 'Next 1 hour'},
    '6h': {'type': 'hourly', 'hours': 6, 'steps': [1, 2, 3, 4, 5, 6], 'label': 'Next 6 hours'},
    '12h': {'type': 'hourly', 'hours': 12, 'steps': [2, 4, 6, 8, 10, 12], 'label': 'Next 12 hours'},
    '24h': {'type': 'hourly', 'hours': 24, 'steps': [3, 6, 9, 12, 15, 18, 21, 24], 'label': 'Next 24 hours'},
    '7d': {'type': 'daily', 'days': 7, 'label': 'Next 7 days'},
}


def predict_water(
    location: str = 'Nagpur (City-wide)',
    horizon_key: str = '7d',
    db_path: Path | None = None,
    user_id: int | None = None,
) -> dict:
    horizon = HORIZON_OPTIONS.get(horizon_key, HORIZON_OPTIONS['7d'])
    chosen_loc = location if location in NAGPUR_LOCATIONS['water'] else 'Nagpur (City-wide)'

    if 'Meter Data Required' in chosen_loc:
        return {
            'available': False,
            'category': 'water',
            'location': chosen_loc,
            'message': (
                f'Zone-level meter prediction for {chosen_loc} is currently unavailable '
                'because only city-wide Nagpur water consumption records exist. '
                'Select "Nagpur (City-wide)" to generate a valid forecast.'
            ),
            'data_quality': 'INSUFFICIENT_METER_DATA',
            'available_locations': NAGPUR_LOCATIONS['water'],
            'available_horizons': [{'key': k, 'label': v['label']} for k, v in HORIZON_OPTIONS.items()],
        }

    loaded = load_metric_series('water_consumption', allow_synthetic=True)
    series = loaded['series']
    if not series:
        return {
            'available': False,
            'category': 'water',
            'location': chosen_loc,
            'message': 'Insufficient historical Nagpur water usage data to run forecasting.',
            'data_quality': loaded['data_quality'],
        }

    dates = [datetime.strptime(r['date'], '%Y-%m-%d') for r in series]
    values = np.array([float(r['value']) for r in series], dtype=float)
    base_date = dates[0]

    X, y, _ = build_supervised_dataset(dates, values, base_date)
    if len(y) < 15:
        return {
            'available': False,
            'category': 'water',
            'location': chosen_loc,
            'message': 'Insufficient supervised samples for water demand forecasting.',
            'data_quality': 'INSUFFICIENT_DATA',
        }

    val_size = max(5, int(len(y) * 0.2))
    train_size = len(y) - val_size

    eval_model = ExtraTreesRegressor(
        n_estimators=120,
        max_depth=10,
        min_samples_leaf=2,
        random_state=42,
    )
    eval_model.fit(X[:train_size], y[:train_size])
    val_preds = eval_model.predict(X[train_size:])
    eval_metrics = evaluate_regression(y[train_size:], val_preds)

    final_model = ExtraTreesRegressor(
        n_estimators=120,
        max_depth=10,
        min_samples_leaf=2,
        random_state=42,
    )
    final_model.fit(X, y)

    residuals = y - final_model.predict(X)
    resid_std = float(np.std(residuals)) if len(residuals) > 1 else eval_metrics['rmse']
    interval_base = max(eval_metrics['rmse'], resid_std, 2.0)

    current_val = float(values[-1])
    rolling_30_mean = float(np.mean(values[-30:]))
    last_date = dates[-1]
    now_dt = datetime.now()
    forecast_points = []

    if horizon['type'] == 'daily':
        history = list(values)
        for step in range(1, horizon['days'] + 1):
            target_dt = last_date + timedelta(days=step)
            x_step = build_single_feature_vector(target_dt, history, base_date)
            pred_val = float(np.clip(final_model.predict(x_step)[0], 0.0, 2000.0))
            history.append(pred_val)
            spread = 1.96 * interval_base * math.sqrt(1.0 + step / len(values))
            forecast_points.append(
                {
                    'date': target_dt.strftime('%Y-%m-%d'),
                    'step_label': f'Day +{step}',
                    'predicted': round(pred_val, 1),
                    'lower': round(float(np.clip(pred_val - spread, 0.0, 2000.0)), 1),
                    'upper': round(float(np.clip(pred_val + spread, 0.0, 2000.0)), 1),
                }
            )
        horizon_days_stored = horizon['days']
    else:
        next_dt = last_date + timedelta(days=1)
        x_next = build_single_feature_vector(next_dt, list(values), base_date)
        ml_next_24h = float(np.clip(final_model.predict(x_next)[0], 0.0, 2000.0))
        for hr in horizon['steps']:
            frac = hr / 24.0
            pred_val = float(np.clip(current_val + (ml_next_24h - current_val) * frac, 0.0, 2000.0))
            spread = 1.96 * interval_base * math.sqrt(0.35 + frac * 0.65)
            ts_label = (now_dt + timedelta(hours=hr)).strftime('%H:%M')
            forecast_points.append(
                {
                    'date': f'+{hr}h ({ts_label})',
                    'step_label': f'+{hr}h',
                    'predicted': round(pred_val, 1),
                    'lower': round(float(np.clip(pred_val - spread, 0.0, 2000.0)), 1),
                    'upper': round(float(np.clip(pred_val + spread, 0.0, 2000.0)), 1),
                }
            )
        horizon_days_stored = 1

    end_pred = forecast_points[-1]['predicted']
    trend_dir, pct_change = compute_trend(current_val, end_pred, pct_threshold=1.5)

    if trend_dir == 'increase':
        insight = (
            f"Water consumption in Nagpur is expected to increase by {abs(pct_change)}% "
            f"over the {horizon['label'].lower()} ({current_val:.1f} → {end_pred:.1f} ML/day)."
        )
    elif trend_dir == 'decrease':
        insight = (
            f"Water consumption in Nagpur is expected to decrease by {abs(pct_change)}% "
            f"over the {horizon['label'].lower()} ({current_val:.1f} → {end_pred:.1f} ML/day)."
        )
    else:
        insight = (
            f"Water consumption in Nagpur is expected to remain stable over the "
            f"{horizon['label'].lower()} (~{end_pred:.1f} ML/day)."
        )

    data_limitations = []
    if loaded['is_synthetic']:
        data_limitations.append(
            'DEMO PREDICTION: Trained on Nagpur synthetic daily water dataset (not live Orange City Water feeds).'
        )
    if horizon['type'] == 'hourly':
        data_limitations.append(
            'Sub-daily smart meter readings unavailable; hourly steps are interpolated from the daily ML model anchor.'
        )
    data_limitations.append(
        'Supply vs demand shortage indicator unavailable — verified daily water supply capacity data is not connected.'
    )

    created_at = now_dt.strftime('%Y-%m-%d %H:%M:%S')
    historical_points = [
        {'date': r['date'], 'actual': round(float(r['value']), 1)} for r in series[-30:]
    ]

    result = {
        'available': True,
        'category': 'water',
        'label': 'Water Demand / Consumption',
        'unit': 'ML/day',
        'color': '#0EA5E9',
        'location': chosen_loc,
        'horizon_key': horizon_key,
        'horizon_label': horizon['label'],
        'horizon_days': horizon_days_stored,
        'model_name': 'ExtraTreesRegressor (Lag + Rolling + Seasonal Features)',
        'model_version': MODEL_VERSION,
        'training_samples': len(y),
        'holdout_samples': eval_metrics['holdout_samples'],
        'mae': eval_metrics['mae'],
        'rmse': eval_metrics['rmse'],
        'r2': eval_metrics['r2'],
        'accuracy': None,
        'accuracy_label': None,
        'evaluation': eval_metrics,
        'data_quality': loaded['data_quality'],
        'is_synthetic': loaded['is_synthetic'],
        'source_info': loaded['source_info'],
        'last_updated': series[-1]['date'],
        'prediction_date': created_at,
        'current_conditions': {
            'value': round(current_val, 1),
            'unit': 'ML/day',
            'status': 'Normal' if current_val <= rolling_30_mean * 1.15 else 'Elevated',
            'rolling_30_mean': round(rolling_30_mean, 1),
            'shortage_indicator': 'Unavailable (Supply dataset not connected)',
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
            else 'Verified NMC / OCW Historical Model'
        ),
        'limitations': data_limitations,
        'historical': historical_points,
        'forecast': forecast_points,
        'next_step': forecast_points[0],
        'available_horizons': [{'key': k, 'label': v['label']} for k, v in HORIZON_OPTIONS.items()],
        'available_locations': NAGPUR_LOCATIONS['water'],
    }

    if db_path is not None:
        persist_prediction(
            db_path=db_path,
            user_id=user_id,
            category='water',
            location=chosen_loc,
            horizon_days=horizon_days_stored,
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
