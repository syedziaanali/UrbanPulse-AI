"""Air Quality forecasting service for Nagpur, Maharashtra.

Model: scikit-learn GradientBoostingRegressor trained chronologically on past-only
lag/rolling/seasonal features. Evaluates MAE, RMSE, R2, and CPCB category
classification accuracy on a chronological holdout split.

Horizons: 1 hour, 3 hours, 6 hours, 12 hours, 24 hours.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
from sklearn.ensemble import GradientBoostingRegressor

from services.nagpur_data import classify_cpcb_aqi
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
from services.weather import get_nagpur_weather_and_aqi

HORIZON_OPTIONS = {
    '1h': {'hours': 1, 'steps': [1], 'label': 'Next 1 hour'},
    '3h': {'hours': 3, 'steps': [1, 2, 3], 'label': 'Next 3 hours'},
    '6h': {'hours': 6, 'steps': [1, 2, 3, 4, 5, 6], 'label': 'Next 6 hours'},
    '12h': {'hours': 12, 'steps': [2, 4, 6, 8, 10, 12], 'label': 'Next 12 hours'},
    '24h': {'hours': 24, 'steps': [3, 6, 9, 12, 15, 18, 21, 24], 'label': 'Next 24 hours'},
}


def predict_air_quality(
    location: str = 'Nagpur (City-wide)',
    horizon_key: str = '24h',
    db_path: Path | None = None,
    user_id: int | None = None,
) -> dict:
    horizon = HORIZON_OPTIONS.get(horizon_key, HORIZON_OPTIONS['24h'])
    chosen_loc = location if location in NAGPUR_LOCATIONS['air_quality'] else 'Nagpur (City-wide)'

    loaded = load_metric_series('air_quality_aqi', allow_synthetic=True)
    series = loaded['series']
    if not series:
        return {
            'available': False,
            'category': 'air_quality',
            'location': chosen_loc,
            'message': 'Insufficient historical Nagpur air quality data to run forecasting.',
            'data_quality': loaded['data_quality'],
        }

    dates = [datetime.strptime(r['date'], '%Y-%m-%d') for r in series]
    values = np.array([float(r['value']) for r in series], dtype=float)
    base_date = dates[0]

    X, y, _ = build_supervised_dataset(dates, values, base_date)
    if len(y) < 15:
        return {
            'available': False,
            'category': 'air_quality',
            'location': chosen_loc,
            'message': 'Insufficient supervised samples for air quality forecasting.',
            'data_quality': 'INSUFFICIENT_DATA',
        }

    val_size = max(5, int(len(y) * 0.2))
    train_size = len(y) - val_size

    eval_model = GradientBoostingRegressor(
        n_estimators=100,
        max_depth=3,
        learning_rate=0.06,
        random_state=42,
    )
    eval_model.fit(X[:train_size], y[:train_size])
    val_preds = eval_model.predict(X[train_size:])
    eval_metrics = evaluate_regression(y[train_size:], val_preds, classifier_fn=classify_cpcb_aqi)

    final_model = GradientBoostingRegressor(
        n_estimators=100,
        max_depth=3,
        learning_rate=0.06,
        random_state=42,
    )
    final_model.fit(X, y)

    residuals = y - final_model.predict(X)
    resid_std = float(np.std(residuals)) if len(residuals) > 1 else eval_metrics['rmse']
    interval_base = max(eval_metrics['rmse'], resid_std, 1.5)

    # Current conditions & optional live CPCB / weather enrichment
    env = get_nagpur_weather_and_aqi()
    current_val = float(values[-1])
    pollutants = env.get('pollutants') or {}
    sub_pollutants = {
        k: pollutants.get(k, 'Unavailable')
        for k in ['PM2.5', 'PM10', 'NO2', 'SO2', 'CO', 'O3']
    }

    now_dt = datetime.now()
    next_dt = dates[-1] + timedelta(days=1)
    x_next = build_single_feature_vector(next_dt, list(values), base_date)
    ml_next_24h = float(np.clip(final_model.predict(x_next)[0], 0.0, 500.0))

    forecast_points = []
    for hr in horizon['steps']:
        frac = hr / 24.0
        pred_val = float(np.clip(current_val + (ml_next_24h - current_val) * frac, 0.0, 500.0))
        spread = 1.96 * interval_base * math.sqrt(0.3 + frac * 0.7)
        lower = float(np.clip(pred_val - spread, 0.0, 500.0))
        upper = float(np.clip(pred_val + spread, 0.0, 500.0))
        ts_label = (now_dt + timedelta(hours=hr)).strftime('%H:%M')
        forecast_points.append(
            {
                'date': f'+{hr}h ({ts_label})',
                'step_label': f'+{hr}h',
                'predicted': round(pred_val, 1),
                'lower': round(lower, 1),
                'upper': round(upper, 1),
                'category_level': classify_cpcb_aqi(pred_val),
            }
        )

    end_pred = forecast_points[-1]['predicted']
    trend_dir, pct_change = compute_trend(current_val, end_pred, pct_threshold=1.5)
    current_cat = classify_cpcb_aqi(current_val)
    future_cat = classify_cpcb_aqi(end_pred)

    if trend_dir == 'increase':
        insight = (
            f"Air quality in {chosen_loc} is expected to deteriorate over the "
            f"{horizon['label'].lower()} (AQI {current_val:.0f} → {end_pred:.0f}, "
            f"{current_cat} to {future_cat})."
        )
    elif trend_dir == 'decrease':
        insight = (
            f"Air quality in {chosen_loc} is expected to improve over the "
            f"{horizon['label'].lower()} (AQI {current_val:.0f} → {end_pred:.0f}, "
            f"{current_cat} to {future_cat})."
        )
    else:
        insight = (
            f"Air quality in {chosen_loc} is expected to remain stable over the "
            f"{horizon['label'].lower()} (AQI ~{end_pred:.0f}, {future_cat})."
        )

    data_limitations = []
    if loaded['is_synthetic']:
        data_limitations.append(
            'DEMO PREDICTION: Trained on Nagpur synthetic daily AQI dataset (not live CPCB station logs).'
        )
    if all(v == 'Unavailable' for v in sub_pollutants.values()):
        data_limitations.append(
            'Individual pollutant forecasts (PM2.5, PM10, NO2, SO2, CO, O3) unavailable until live '
            'data.gov.in CPCB station feed is configured.'
        )
    if env.get('temp_c') is None:
        data_limitations.append(
            'Meteorological inputs (temperature, humidity, wind) unavailable; configure OPENWEATHER_API_KEY.'
        )

    created_at = now_dt.strftime('%Y-%m-%d %H:%M:%S')
    historical_points = [
        {'date': r['date'], 'actual': round(float(r['value']), 1)} for r in series[-30:]
    ]

    result = {
        'available': True,
        'category': 'air_quality',
        'label': 'Air Quality (AQI)',
        'unit': 'AQI index',
        'color': '#22A06B',
        'location': chosen_loc,
        'horizon_key': horizon_key,
        'horizon_label': horizon['label'],
        'horizon_days': 1,
        'model_name': 'GradientBoostingRegressor (Lag + Rolling + Seasonal Features)',
        'model_version': MODEL_VERSION,
        'training_samples': len(y),
        'holdout_samples': eval_metrics['holdout_samples'],
        'mae': eval_metrics['mae'],
        'rmse': eval_metrics['rmse'],
        'r2': eval_metrics['r2'],
        'accuracy': eval_metrics['accuracy'],
        'accuracy_label': 'CPCB Category Accuracy',
        'evaluation': eval_metrics,
        'data_quality': loaded['data_quality'],
        'is_synthetic': loaded['is_synthetic'],
        'source_info': loaded['source_info'],
        'last_updated': series[-1]['date'],
        'prediction_date': created_at,
        'current_conditions': {
            'value': round(current_val, 1),
            'unit': 'AQI index',
            'status': current_cat,
            'pollutants': sub_pollutants,
            'temp_c': env.get('temp_c'),
            'weather_condition': env.get('condition') or 'Unavailable',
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
            else 'Verified CPCB Historical Model'
        ),
        'limitations': data_limitations,
        'historical': historical_points,
        'forecast': forecast_points,
        'next_step': forecast_points[0],
        'available_horizons': [{'key': k, 'label': v['label']} for k, v in HORIZON_OPTIONS.items()],
        'available_locations': NAGPUR_LOCATIONS['air_quality'],
    }

    if db_path is not None:
        persist_prediction(
            db_path=db_path,
            user_id=user_id,
            category='air_quality',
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
