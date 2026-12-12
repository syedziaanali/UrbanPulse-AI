"""Shared utilities for UrbanPulse AI multi-parameter Nagpur prediction engine.

Provides strict separation of synthetic vs real training records, chronological
feature engineering (zero future-data leakage), holdout evaluation metrics
(MAE, RMSE, R2, classification accuracy), residual intervals, and SQLite
persistence for prediction_records.
"""

from __future__ import annotations

import json
import math
import sqlite3
from datetime import datetime
from pathlib import Path

import numpy as np
from sklearn.metrics import accuracy_score, mean_absolute_error, mean_squared_error, r2_score

from services.nagpur_data import load_nagpur_metrics_csv

MODEL_VERSION = 'v2.0'
MIN_TRAINING_SAMPLES = 20

# Nagpur-only approved scopes / corridors
NAGPUR_LOCATIONS = {
    'traffic': [
        'Nagpur (City-wide)',
        'Sitabuldi Variety Square',
        'Wardha Road - Ajni Square',
        'Amravati Road - Ravi Nagar',
        'Central Avenue - Agrasen Chowk',
        'Sadar Kingsway',
    ],
    'air_quality': [
        'Nagpur (City-wide)',
        'Civil Lines / Seminary Hills',
        'Ambazari / Dharampeth',
        'Sitabuldi / Zero Mile',
        'Wardha Road / Somalwada',
    ],
    'waste': [
        'Nagpur (City-wide)',
        'Dharampeth Zone (Ward Data Required)',
        'Hanuman Nagar Zone (Ward Data Required)',
        'Lakadganj Zone (Ward Data Required)',
    ],
    'water': [
        'Nagpur (City-wide)',
        'Ambazari Supply Zone (Meter Data Required)',
        'Gorewada Supply Zone (Meter Data Required)',
        'Pench Supply Zone (Meter Data Required)',
    ],
}


def load_metric_series(metric_key: str, allow_synthetic: bool = True) -> dict:
    """Load chronological Nagpur series for one metric without mixing real and synthetic rows."""
    all_rows = load_nagpur_metrics_csv()
    rows = [r for r in all_rows if r['metric'] == metric_key]
    if not rows:
        return {
            'series': [],
            'data_quality': 'INSUFFICIENT_DATA',
            'is_synthetic': False,
            'source_info': 'No dataset records found',
        }

    real_rows = [r for r in rows if str(r.get('is_real_data', '')).lower() == 'true']
    synth_rows = [r for r in rows if str(r.get('is_real_data', '')).lower() != 'true']

    # Never mix real and synthetic training records
    if len(real_rows) >= MIN_TRAINING_SAMPLES:
        chosen = real_rows
        data_quality = 'VERIFIED_REAL'
        is_synthetic = False
    elif allow_synthetic and len(synth_rows) >= MIN_TRAINING_SAMPLES:
        chosen = synth_rows
        data_quality = 'SYNTHETIC_DEMO'
        is_synthetic = True
    else:
        return {
            'series': [],
            'data_quality': 'INSUFFICIENT_DATA',
            'is_synthetic': False,
            'source_info': 'Insufficient verified Nagpur readings',
        }

    chosen.sort(key=lambda r: r['date'])
    latest = chosen[-1]
    source_name = latest.get('source') or 'Nagpur Dataset'
    status = latest.get('status') or data_quality
    return {
        'series': chosen,
        'data_quality': data_quality,
        'is_synthetic': is_synthetic,
        'source_info': source_name,
    }


def build_supervised_dataset(
    dates: list[datetime],
    values: np.ndarray,
    base_date: datetime,
) -> tuple[np.ndarray, np.ndarray, list[int]]:
    """Create chronological feature matrix X and targets y using past-only lags (no leakage)."""
    X_rows: list[list[float]] = []
    y_rows: list[float] = []
    target_indices: list[int] = []

    for i in range(7, len(values)):
        dt = dates[i]
        lag1 = float(values[i - 1])
        lag2 = float(values[i - 2])
        lag7 = float(values[i - 7])
        roll7 = float(np.mean(values[i - 7 : i]))
        start30 = max(0, i - 30)
        roll30 = float(np.mean(values[start30:i]))
        day_idx = float((dt - base_date).days)
        dow = float(dt.weekday())
        is_weekend = 1.0 if dt.weekday() >= 5 else 0.0
        doy = float(dt.timetuple().tm_yday)
        sin_month = math.sin(2.0 * math.pi * doy / 365.25)
        cos_month = math.cos(2.0 * math.pi * doy / 365.25)
        sin_dow = math.sin(2.0 * math.pi * dow / 7.0)
        cos_dow = math.cos(2.0 * math.pi * dow / 7.0)

        X_rows.append(
            [
                day_idx,
                lag1,
                lag2,
                lag7,
                roll7,
                roll30,
                is_weekend,
                sin_dow,
                cos_dow,
                sin_month,
                cos_month,
            ]
        )
        y_rows.append(float(values[i]))
        target_indices.append(i)

    return np.array(X_rows, dtype=float), np.array(y_rows, dtype=float), target_indices


def build_single_feature_vector(
    target_dt: datetime,
    history: list[float],
    base_date: datetime,
) -> np.ndarray:
    """Construct one feature row strictly from prior history up to t-1."""
    lag1 = float(history[-1])
    lag2 = float(history[-2]) if len(history) >= 2 else lag1
    lag7 = float(history[-7]) if len(history) >= 7 else lag1
    roll7 = float(np.mean(history[-7:]))
    roll30 = float(np.mean(history[-30:]))
    day_idx = float((target_dt - base_date).days)
    dow = float(target_dt.weekday())
    is_weekend = 1.0 if target_dt.weekday() >= 5 else 0.0
    doy = float(target_dt.timetuple().tm_yday)
    sin_month = math.sin(2.0 * math.pi * doy / 365.25)
    cos_month = math.cos(2.0 * math.pi * doy / 365.25)
    sin_dow = math.sin(2.0 * math.pi * dow / 7.0)
    cos_dow = math.cos(2.0 * math.pi * dow / 7.0)
    return np.array(
        [[day_idx, lag1, lag2, lag7, roll7, roll30, is_weekend, sin_dow, cos_dow, sin_month, cos_month]],
        dtype=float,
    )


def evaluate_regression(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    classifier_fn=None,
) -> dict:
    """Compute honest holdout metrics: MAE, RMSE, R2, and optional classification accuracy."""
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(math.sqrt(mean_squared_error(y_true, y_pred)))
    r2 = float(r2_score(y_true, y_pred)) if len(y_true) >= 2 and np.std(y_true) > 0 else 0.0
    out = {
        'mae': round(mae, 2),
        'rmse': round(rmse, 2),
        'r2': round(r2, 3),
        'accuracy': None,
        'holdout_samples': int(len(y_true)),
    }
    if classifier_fn is not None and len(y_true) > 0:
        true_labels = [classifier_fn(float(v)) for v in y_true]
        pred_labels = [classifier_fn(float(v)) for v in y_pred]
        out['accuracy'] = round(float(accuracy_score(true_labels, pred_labels)) * 100.0, 1)
    return out


def compute_trend(current_val: float, end_pred_val: float, pct_threshold: float = 2.0) -> tuple[str, float]:
    """Compare end-of-horizon prediction against current reading."""
    if current_val == 0:
        return 'stable', 0.0
    pct_change = ((end_pred_val - current_val) / abs(current_val)) * 100.0
    if pct_change >= pct_threshold:
        return 'increase', round(pct_change, 1)
    if pct_change <= -pct_threshold:
        return 'decrease', round(pct_change, 1)
    return 'stable', round(pct_change, 1)


def persist_prediction(
    db_path: Path,
    user_id: int | None,
    category: str,
    location: str,
    horizon_days: int,
    horizon_label: str,
    model_name: str,
    eval_metrics: dict,
    data_quality: str,
    source_info: str,
    insight_text: str,
    forecast_points: list[dict],
    created_at: str,
) -> None:
    """Save prediction output separately from actual historical readings."""
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        """
        INSERT INTO prediction_records (
            user_id, category, location, horizon_days, horizon_label,
            model_name, model_version, mae, rmse, r2_score, accuracy_score,
            data_quality, evaluation_json, insight_text, source_info,
            predicted_json, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            category,
            location,
            horizon_days,
            horizon_label,
            model_name,
            MODEL_VERSION,
            eval_metrics.get('mae'),
            eval_metrics.get('rmse'),
            eval_metrics.get('r2'),
            eval_metrics.get('accuracy'),
            data_quality,
            json.dumps(eval_metrics),
            insight_text,
            source_info,
            json.dumps(forecast_points),
            created_at,
        ),
    )
    conn.commit()
    conn.close()
