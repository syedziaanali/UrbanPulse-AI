"""Modular AI Assistant service for UrbanPulse AI (Nagpur).

Grounds responses strictly in Nagpur's database, CSV metrics, Prediction Center
outputs, and complaint counts. Optional external LLM provider can be wired via
OPENAI_API_KEY in `.env` without changing routes or UI.
"""

import json
import os
import sqlite3
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

from services.nagpur_data import get_dashboard_metrics
from services.prediction import get_recent_predictions
from services.rag_service import retrieve_context


def _load_db_context(db_path: Path | None) -> dict:
    """Gather safe aggregated Nagpur context without exposing private user data."""
    dash = get_dashboard_metrics()
    ctx = {'dashboard': dash, 'complaints': {'total': 0, 'by_status': {}}, 'predictions': []}

    if db_path and db_path.exists():
        conn = sqlite3.connect(str(db_path))
        try:
            rows = conn.execute(
                'SELECT status, COUNT(*) FROM complaints GROUP BY status'
            ).fetchall()
            total = sum(r[1] for r in rows)
            ctx['complaints'] = {
                'total': total,
                'by_status': {r[0]: r[1] for r in rows},
            }
        except sqlite3.Error:
            pass
        finally:
            conn.close()

        try:
            ctx['predictions'] = get_recent_predictions(db_path, limit=3)
        except sqlite3.Error:
            ctx['predictions'] = []

    return ctx


def _call_external_llm(question: str, context: dict) -> str | None:
    """Optional modular OpenAI-compatible LLM call when OPENAI_API_KEY is configured."""
    api_key = (os.environ.get('OPENAI_API_KEY') or '').strip()
    if not api_key:
        return None

    system_prompt = (
        'You are UrbanPulse AI, the Smart City Intelligence Assistant strictly for '
        'Nagpur, Maharashtra, India. Answer concisely using ONLY the provided Nagpur '
        'database context. Clearly distinguish historical/sample metrics, live records, '
        'and predicted forecasts. Never invent numbers. Never expose private user info.\n\n'
        f'Context JSON:\n{json.dumps(context)}'
    )

    body = json.dumps(
        {
            'model': os.environ.get('OPENAI_MODEL', 'gpt-4o-mini'),
            'messages': [
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': question},
            ],
            'temperature': 0.2,
        }
    ).encode('utf-8')

    req = urllib.request.Request(
        os.environ.get('OPENAI_API_URL', 'https://api.openai.com/v1/chat/completions'),
        data=body,
        headers={
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {api_key}',
        },
        method='POST',
    )
    try:
        with urllib.request.urlopen(req, timeout=8.0) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            return data['choices'][0]['message']['content'].strip()
    except (urllib.error.URLError, KeyError, IndexError, ValueError, TimeoutError):
        return None


def generate_city_insight(question: str, db_path: Path | None = None) -> dict:
    """Answer user questions using Nagpur's database, predictions, and optional LLM API."""
    prompt = (question or '').strip()
    lowered = prompt.lower()
    ctx = _load_db_context(db_path)
    dash = ctx['dashboard']
    complaints = ctx['complaints']
    preds = ctx['predictions']

    if not prompt:
        return {
            'reply': (
                "Ask me about Nagpur's AQI, traffic congestion index, waste collection, "
                "water usage, recent trends, forecasts, or registered complaints."
            ),
            'city': 'Nagpur',
            'source': 'UrbanPulse AI Local Engine',
            'timestamp': datetime.now().strftime('%I:%M %p'),
        }

    # Retrieve grounded Nagpur context via TF-IDF RAG pipeline
    rag_result = retrieve_context(prompt, db_path=db_path, top_k=3)
    citations = [
        {'source': r['source'], 'title': r['title'], 'score': r['similarity_score']}
        for r in rag_result.get('results', [])
    ]
    ctx['rag_retrieved'] = rag_result.get('results', [])

    # Try external LLM first if API key is configured
    llm_reply = _call_external_llm(prompt, ctx)
    if llm_reply:
        return {
            'reply': llm_reply,
            'city': 'Nagpur',
            'source': 'Connected LLM API (RAG-grounded in Nagpur DB)',
            'citations': citations,
            'timestamp': datetime.now().strftime('%I:%M %p'),
        }

    if not dash.get('available'):
        return {
            'reply': 'Data Currently Unavailable for Nagpur city metrics.',
            'city': 'Nagpur',
            'source': 'UrbanPulse AI DB',
            'timestamp': datetime.now().strftime('%I:%M %p'),
        }

    t_val = dash['traffic']['value']
    t_delta = dash['traffic']['delta_text']
    a_val = dash['aqi']['value']
    a_status = dash['aqi']['status']
    w_val = dash['waste']['value']
    wa_val = dash['water']['value']
    date_str = dash['date']
    src_note = f"Source: {dash['source']} (data date: {date_str})."

    if any(k in lowered for k in ('complaint', 'issue', 'report', 'ticket')):
        if complaints['total'] == 0:
            reply = 'There are currently 0 citizen complaints registered in the Nagpur database.'
        else:
            breakdown = ', '.join(f'{k}: {v}' for k, v in complaints['by_status'].items())
            reply = (
                f"There are currently {complaints['total']} registered citizen complaints "
                f"in Nagpur ({breakdown})."
            )
        source_used = 'Complaints Database (Live)'
    elif any(k in lowered for k in ('predict', 'forecast', 'future', 'tomorrow')):
        if preds:
            p = preds[0]
            reply = (
                f"Latest ML Forecast (PREDICTED, not actual): {p['category']} for {p['location']} "
                f"predicts {p['next_day_value']} on {p['next_day_date']} using {p['model_name']}."
            )
            source_used = 'Prediction Records (Predicted)'
        else:
            reply = (
                'No ML predictions have been generated yet. Open the Prediction Center '
                'to run a forecast on Nagpur historical records.'
            )
            source_used = 'Prediction Center'
    elif any(k in lowered for k in ('traffic', 'road', 'jam', 'congestion', 'commute')):
        reply = (
            f"Nagpur Traffic Congestion Index ({date_str}): {t_val}% ({t_delta}). "
            f"Recent 7-day trend: {dash['traffic']['sparkline']}. {src_note}"
        )
        source_used = dash['source']
    elif any(k in lowered for k in ('air', 'aqi', 'pollution', 'pm2.5', 'quality')):
        reply = (
            f"Nagpur Air Quality ({date_str}): AQI {a_val} ({a_status}). "
            f"Recent 7-day AQI trend: {dash['aqi']['sparkline']}. {src_note}"
        )
        source_used = dash['source']
    elif any(k in lowered for k in ('waste', 'garbage', 'trash', 'collection', 'clean')):
        reply = (
            f"Nagpur Waste Collected ({date_str}): {w_val} tonnes/day. "
            f"Recent 7-day values: {dash['waste']['sparkline']}. {src_note}"
        )
        source_used = dash['source']
    elif any(k in lowered for k in ('water', 'supply', 'reservoir', 'usage', 'consumption')):
        reply = (
            f"Nagpur Water Consumption ({date_str}): {wa_val} ML/day. "
            f"Recent 7-day values: {dash['water']['sparkline']}. {src_note}"
        )
        source_used = dash['source']
    elif any(k in lowered for k in ('attention', 'priority', 'risk', 'alert')):
        notes = []
        if a_val >= 85:
            notes.append(f'Air Quality is at AQI {a_val} ({a_status}) — elevated vs earlier in the week.')
        if t_val >= 70:
            notes.append(f'Traffic Index is elevated at {t_val}%.')
        if complaints['total'] > 0:
            open_cnt = sum(
                v for k, v in complaints['by_status'].items() if k not in ('Resolved', 'Rejected')
            )
            if open_cnt > 0:
                notes.append(f'{open_cnt} open citizen complaint(s) require follow-up.')
        reply = (
            'Areas needing attention in Nagpur: ' + ' '.join(notes) + f' {src_note}'
            if notes
            else f'All tracked Nagpur metrics are within normal ranges on {date_str}. {src_note}'
        )
        source_used = dash['source']
    else:
        reply = (
            f"Nagpur Summary ({date_str}) — Traffic Index: {t_val}% ({t_delta}), "
            f"AQI: {a_val} ({a_status}), Waste Collected: {w_val} tonnes/day, "
            f"Water Consumption: {wa_val} ML/day. Registered complaints: {complaints['total']}. "
            f"{src_note}"
        )
        source_used = dash['source']

    return {
        'reply': reply,
        'city': 'Nagpur',
        'source': source_used,
        'timestamp': datetime.now().strftime('%I:%M %p'),
    }
