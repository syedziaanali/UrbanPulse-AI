"""Unified dispatcher for UrbanPulse AI's multi-parameter Nagpur prediction engine.

Delegates each smart city category to its dedicated ML service:
- services.traffic_prediction      (RandomForestRegressor)
- services.air_quality_prediction  (GradientBoostingRegressor)
- services.waste_prediction        (Ridge Regression)
- services.water_prediction        (ExtraTreesRegressor)
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from services.air_quality_prediction import predict_air_quality
from services.traffic_prediction import predict_traffic
from services.waste_prediction import predict_waste
from services.water_prediction import predict_water


def _map_days_to_horizon(category: str, horizon_days: int) -> str:
    if category == 'traffic':
        return '60m'
    if category == 'air_quality':
        return '24h'
    if category == 'waste':
        if horizon_days <= 1:
            return '1d'
        if horizon_days <= 3:
            return '3d'
        return '7d'
    if category == 'water':
        return '24h' if horizon_days <= 1 else '7d'
    return '7d'


def generate_nagpur_prediction(
    category: str,
    location: str,
    horizon_days: int,
    db_path: Path,
    user_id: int | None = None,
    horizon_key: str | None = None,
) -> dict:
    """Route prediction requests to the dedicated category service."""
    cat = (category or 'traffic').strip().lower().replace('-', '_')
    key = horizon_key or _map_days_to_horizon(cat, horizon_days)

    if cat == 'traffic':
        return predict_traffic(location=location, horizon_key=key, db_path=db_path, user_id=user_id)
    if cat == 'air_quality':
        return predict_air_quality(location=location, horizon_key=key, db_path=db_path, user_id=user_id)
    if cat == 'waste':
        return predict_waste(location=location, horizon_key=key, db_path=db_path, user_id=user_id)
    if cat == 'water':
        return predict_water(location=location, horizon_key=key, db_path=db_path, user_id=user_id)

    return {'available': False, 'message': f'Unknown prediction category: {category}'}


def get_recent_predictions(db_path: Path, limit: int = 12) -> list[dict]:
    """Return recently generated prediction records with extended evaluation metadata."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """
        SELECT id, category, location, horizon_days, horizon_label, model_name,
               model_version, mae, rmse, r2_score, accuracy_score, data_quality,
               source_info, insight_text, predicted_json, created_at
        FROM prediction_records
        ORDER BY id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    conn.close()

    out = []
    for r in rows:
        item = dict(r)
        if item.get('source_info'):
            item['source_info'] = item['source_info'].replace(' (DEMO_ONLY)', '').replace('(DEMO_ONLY)', '').strip()
        try:
            pts = json.loads(item['predicted_json'])
            item['next_day_value'] = pts[0]['predicted'] if pts else None
            item['next_day_date'] = pts[0].get('step_label') or pts[0].get('date') if pts else None
        except (ValueError, KeyError, IndexError):
            item['next_day_value'] = None
            item['next_day_date'] = None
        out.append(item)
    return out
