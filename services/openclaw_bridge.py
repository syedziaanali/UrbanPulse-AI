"""OpenClaw agent skill bridge service for UrbanPulse AI (Nagpur).

Allows an OpenClaw agent to discover and execute validated Nagpur smart-city
actions via /api/openclaw/tools and /api/openclaw/execute without exposing
secrets or private user information.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from services.google_traffic_service import fetch_road_traffic
from services.nagpur_data import get_dashboard_metrics
from services.prediction import generate_nagpur_prediction
from services.rag_service import answer_with_rag

MANIFEST_PATH = Path(__file__).resolve().parent.parent / 'openclaw' / 'manifest.json'


def get_openclaw_manifest() -> dict:
    if MANIFEST_PATH.exists():
        return json.loads(MANIFEST_PATH.read_text(encoding='utf-8'))
    return {'name': 'urbanpulse-ai-nagpur', 'actions': []}


def _complaints_summary(db_path: Path) -> dict:
    if not db_path.exists():
        return {'total': 0, 'by_status': {}}
    conn = sqlite3.connect(str(db_path))
    try:
        rows = conn.execute('SELECT status, COUNT(*) FROM complaints GROUP BY status').fetchall()
        return {'total': sum(r[1] for r in rows), 'by_status': {r[0]: r[1] for r in rows}}
    except sqlite3.Error:
        return {'total': 0, 'by_status': {}}
    finally:
        conn.close()


def execute_openclaw_action(action: str, params: dict | None, db_path: Path) -> tuple[dict, int]:
    """Validate and execute one OpenClaw action for Nagpur."""
    act = (action or '').strip().lower()
    p = params if isinstance(params, dict) else {}

    if act == 'get_city_metrics':
        return {'action': act, 'city': 'Nagpur', 'data': get_dashboard_metrics()}, 200
    if act == 'query_rag':
        query = str(p.get('query') or '').strip()
        if not query:
            return {'error': 'Parameter "query" is required for query_rag.'}, 400
        top_k = int(p.get('top_k', 3))
        return {'action': act, 'city': 'Nagpur', 'data': answer_with_rag(query, db_path=db_path, top_k=top_k)}, 200
    if act == 'run_prediction':
        category = str(p.get('category') or 'traffic').strip()
        location = str(p.get('location') or 'Nagpur (City-wide)').strip()
        horizon = str(p.get('horizon') or '').strip() or None
        res = generate_nagpur_prediction(category, location, 7, db_path, user_id=None, horizon_key=horizon)
        return {'action': act, 'city': 'Nagpur', 'data': res}, 200
    if act == 'get_traffic_routes':
        road = str(p.get('road') or 'all').strip()
        return {'action': act, 'city': 'Nagpur', 'data': fetch_road_traffic(road_id=road)}, 200
    if act == 'get_complaints_summary':
        return {'action': act, 'city': 'Nagpur', 'data': _complaints_summary(db_path)}, 200

    return {
        'error': f'Unsupported OpenClaw action: {action}',
        'supported_actions': [
            'get_city_metrics',
            'query_rag',
            'run_prediction',
            'get_traffic_routes',
            'get_complaints_summary',
        ],
    }, 400
