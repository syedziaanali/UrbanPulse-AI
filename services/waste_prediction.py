"""Waste generation & collection forecasting service for Nagpur, Maharashtra.

Model: scikit-learn Ridge regression trained chronologically on past-only
lag/rolling/seasonal features. Evaluates MAE, RMSE, and R2 on a chronological
holdout split.

Horizons: Next 1 day, Next 3 days, Next 7 days.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
from sklearn.linear_model import Ridge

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
    '1d': {'days': 1, 'label': 'Next 1 day'},
    '3d': {'days': 3, 'label': 'Next 3 days'},
    '7d': {'days': 7, 'label': 'Next 7 days'},
}


def predict_waste(
    location: str = 'Nagpur (City-wide)',
    horizon_key: str = '7d',
    db_path: Path | None = None,
    user_id: int | None = None,
) -> dict:
    horizon = HORIZON_OPTIONS.get(horizon_key, HORIZON_OPTIONS['7d'])
    chosen_loc = location if location in NAGPUR_LOCATIONS['waste'] else 'Nagpur (City-wide)'

    # Strictly refuse to invent ward-level predictions without ward-level training data
    is_ward_selected = 'Ward Data Required' in chosen_loc

    loaded = load_metric_series('waste_collected', allow_synthetic=True)
    series = loaded['series']
    if not series:
        return {
            'available': False,
            'category': 'waste',
            'location': chosen_loc,
            'message': 'Insufficient historical Nagpur waste data to run forecasting.',
            'data_quality': loaded['data_quality'],
        }

    if is_ward_selected:
        return {
            'available': False,
            'category': 'waste',
            'location': chosen_loc,
            'message': (
                f'Ward-level prediction for {chosen_loc} is currently unavailable because '
                'only city-wide Nagpur waste records exist in the dataset. '
                'Select "Nagpur (City-wide)" to generate a valid forecast.'
            ),
            'data_quality': 'INSUFFICIENT_WARD_DATA',
            'available_locations': NAGPUR_LOCATIONS['waste'],
            'available_horizons': [{'key': k, 'label': v['label']} for k, v in HORIZON_OPTIONS.items()],
        }

    dates = [datetime.strptime(r['date'], '%Y-%m-%d') for r in series]
    values = np.array([float(r['value']) for r in series], dtype=float)
    base_date = dates[0]

    X, y, _ = build_supervised_dataset(dates, values, base_date)
    if len(y) < 15:
        return {
            'available': False,
            'category': 'waste',
            'location': chosen_loc,
            'message': 'Insufficient supervised samples for waste forecasting.',
            'data_quality': 'INSUFFICIENT_DATA',
        }

    val_size = max(5, int(len(y) * 0.2))
    train_size = len(y) - val_size

    eval_model = Ridge(alpha=5.0)
    eval_model.fit(X[:train_size], y[:train_size])
    val_preds = eval_model.predict(X[train_size:])
    eval_metrics = evaluate_regression(y[train_size:], val_preds)

    final_model = Ridge(alpha=5.0)
    final_model.fit(X, y)

    residuals = y - final_model.predict(X)
    resid_std = float(np.std(residuals)) if len(residuals) > 1 else eval_metrics['rmse']
    interval_base = max(eval_metrics['rmse'], resid_std, 2.0)

    # Recursive multi-step daily forecast
    history = list(values)
    last_date = dates[-1]
    rolling_30_mean = float(np.mean(values[-30:]))
    p90_threshold = float(np.percentile(values, 90))

    forecast_points = []
    for step in range(1, horizon['days'] + 1):
        target_dt = last_date + timedelta(days=step)
        x_step = build_single_feature_vector(target_dt, history, base_date)
        pred_val = float(np.clip(final_model.predict(x_step)[0], 0.0, 2000.0))
        history.append(pred_val)
        spread = 1.96 * interval_base * math.sqrt(1.0 + step / len(values))
        lower = float(np.clip(pred_val - spread, 0.0, 2000.0))
        upper = float(np.clip(pred_val + spread, 0.0, 2000.0))
        demand_flag = (
            'High Demand'
            if pred_val >= p90_threshold
            else 'Above Average'
            if pred_val > rolling_30_mean * 1.03
            else 'Normal Demand'
        )
        forecast_points.append(
            {
                'date': target_dt.strftime('%Y-%m-%d'),
                'step_label': f'Day +{step}',
                'predicted': round(pred_val, 1),
                'lower': round(lower, 1),
                'upper': round(upper, 1),
                'demand_status': demand_flag,
            }
        )

    current_val = float(values[-1])
    avg_pred = round(sum(p['predicted'] for p in forecast_points) / len(forecast_points), 1)
    trend_dir, pct_change = compute_trend(current_val, forecast_points[-1]['predicted'], pct_threshold=1.5)

    if trend_dir == 'increase':
        insight = (
            f"Waste collection volume in Nagpur is expected to increase by {abs(pct_change)}% "
            f"over the {horizon['label'].lower()} (forecast avg: {avg_pred} tonnes/day)."
        )
    elif trend_dir == 'decrease':
        insight = (
            f"Waste collection volume in Nagpur is expected to decrease by {abs(pct_change)}% "
            f"over the {horizon['label'].lower()} (forecast avg: {avg_pred} tonnes/day)."
        )
    else:
        insight = (
            f"Waste collection volume in Nagpur is expected to remain steady over the "
            f"{horizon['label'].lower()} (forecast avg: {avg_pred} tonnes/day)."
        )
    if avg_pred >= p90_threshold:
        insight += ' Peak collection demand anticipated — plan additional vehicle capacity.'

    data_limitations = []
    if loaded['is_synthetic']:
        data_limitations.append(
            'DEMO PREDICTION: Trained on Nagpur synthetic daily waste dataset (not live NMC records).'
        )
    data_limitations.append(
        'Ward-level waste allocations and collection vehicle delay data unavailable in current dataset.'
    )

    created_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    historical_points = [
        {'date': r['date'], 'actual': round(float(r['value']), 1)} for r in series[-30:]
    ]

    result = {
        'available': True,
        'category': 'waste',
        'label': 'Waste Generation / Collection',
        'unit': 'tonnes/day',
        'color': '#F97316',
        'location': chosen_loc,
        'horizon_key': horizon_key,
        'horizon_label': horizon['label'],
        'horizon_days': horizon['days'],
        'model_name': 'Ridge Regression (Lag + Rolling + Seasonal Features)',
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
            'unit': 'tonnes/day',
            'status': 'On Track' if current_val <= p90_threshold else 'High Load',
            'rolling_30_mean': round(rolling_30_mean, 1),
            'p90_threshold': round(p90_threshold, 1),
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
            else 'Verified NMC Historical Model'
        ),
        'limitations': data_limitations,
        'historical': historical_points,
        'forecast': forecast_points,
        'next_step': forecast_points[0],
        'available_horizons': [{'key': k, 'label': v['label']} for k, v in HORIZON_OPTIONS.items()],
        'available_locations': NAGPUR_LOCATIONS['waste'],
    }

    if db_path is not None:
        persist_prediction(
            db_path=db_path,
            user_id=user_id,
            category='waste',
            location=chosen_loc,
            horizon_days=horizon['days'],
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
