"""Automated pytest suite for UrbanPulse AI (Nagpur Smart City Platform).

Covers authentication, all 8 modules, Nagpur CSV metrics, analytics, all 4 ML
prediction models, Google Routes traffic service, citizen complaints + RBAC,
reports (JSON/CSV/PDF), RAG retrieval, OpenClaw bridge API, and MCP stdio server.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import app as up_app
from services.google_traffic_service import NAGPUR_ROADS, decode_polyline, process_route_response
from services.nagpur_data import get_dashboard_metrics, load_nagpur_metrics_csv
from services.rag_service import answer_with_rag, get_rag_status


@pytest.fixture()
def client():
    up_app.app.config['TESTING'] = True
    up_app.init_db()
    with up_app.app.test_client() as c:
        yield c


@pytest.fixture()
def auth_client(client):
    resp = client.post(
        '/login',
        data={'email': 'pratik@urbanpulse.ai', 'password': 'Nagpur@2026'},
        follow_redirects=False,
    )
    assert resp.status_code in (301, 302)
    return client


def test_protected_routes_redirect_when_unauthenticated(client):
    for route in ('/dashboard', '/city-map', '/analytics', '/prediction-center', '/complaints', '/reports', '/settings'):
        r = client.get(route, follow_redirects=False)
        assert r.status_code == 302
        assert '/login' in r.headers['Location']


def test_login_invalid_credentials_rejected(client):
    r = client.post('/login', data={'email': 'pratik@urbanpulse.ai', 'password': 'WrongPassword!'})
    assert r.status_code == 200
    assert b'Incorrect password' in r.data


def test_all_eight_modules_render_authenticated(auth_client):
    for route in (
        '/dashboard',
        '/city-map',
        '/analytics',
        '/prediction-center',
        '/ai-assistant',
        '/complaints',
        '/reports',
        '/settings',
    ):
        r = auth_client.get(route)
        assert r.status_code == 200, f'Expected 200 on {route}, got {r.status_code}'


def test_nagpur_metrics_csv_loaded_and_scoped():
    rows = load_nagpur_metrics_csv()
    assert len(rows) >= 1460
    assert {r['city'] for r in rows} == {'Nagpur'}
    dash = get_dashboard_metrics()
    assert dash['available'] is True
    assert 'DEMO_ONLY' not in dash['source']


def test_analytics_api_date_filters(auth_client):
    r7 = auth_client.get('/api/analytics?range=7d')
    assert r7.status_code == 200
    d7 = r7.get_json()
    assert d7['city'] == 'Nagpur'
    assert len(d7['traffic']['values']) == 7

    r30 = auth_client.get('/api/analytics?range=30d')
    assert r30.status_code == 200
    assert len(r30.get_json()['air_quality']['aqi']) == 30


def test_traffic_prediction_random_forest(auth_client):
    r = auth_client.post('/api/predictions/traffic', json={'horizon': '60m', 'location': 'Sitabuldi Variety Square'})
    assert r.status_code == 200
    d = r.get_json()
    assert d['available'] is True
    assert 'RandomForestRegressor' in d['model_name']
    assert len(d['forecast']) == 4
    assert isinstance(d['r2'], float) and d['accuracy'] is not None


def test_air_quality_prediction_gradient_boosting(auth_client):
    r = auth_client.post('/api/predictions/air-quality', json={'horizon': '24h', 'location': 'Nagpur (City-wide)'})
    assert r.status_code == 200
    d = r.get_json()
    assert d['available'] is True
    assert 'GradientBoostingRegressor' in d['model_name']
    assert len(d['forecast']) == 8
    assert d['accuracy'] is not None


def test_waste_prediction_and_ward_guard(auth_client):
    ok = auth_client.post('/api/predictions/waste', json={'horizon': '7d', 'location': 'Nagpur (City-wide)'}).get_json()
    assert ok['available'] is True
    assert 'Ridge Regression' in ok['model_name']
    assert len(ok['forecast']) == 7

    refused = auth_client.post(
        '/api/predictions/waste',
        json={'horizon': '7d', 'location': 'Dharampeth Zone (Ward Data Required)'},
    ).get_json()
    assert refused['available'] is False
    assert refused['data_quality'] == 'INSUFFICIENT_WARD_DATA'


def test_water_prediction_and_meter_guard(auth_client):
    ok = auth_client.post('/api/predictions/water', json={'horizon': '12h', 'location': 'Nagpur (City-wide)'}).get_json()
    assert ok['available'] is True
    assert 'ExtraTreesRegressor' in ok['model_name']
    assert len(ok['forecast']) == 6

    refused = auth_client.post(
        '/api/predictions/water',
        json={'horizon': '7d', 'location': 'Ambazari Supply Zone (Meter Data Required)'},
    ).get_json()
    assert refused['available'] is False
    assert refused['data_quality'] == 'INSUFFICIENT_METER_DATA'


def test_google_routes_polyline_decoding_and_colors():
    pts = decode_polyline('_p~iF~ps|U_ulLnnqC_mqNvxq`@')
    assert len(pts) == 3
    assert abs(pts[0][0] - 38.5) < 0.001
    assert abs(pts[0][1] - (-120.2)) < 0.001

    sample_route = {
        'duration': '900s',
        'staticDuration': '600s',
        'distanceMeters': 5200,
        'polyline': {'encodedPolyline': '_p~iF~ps|U_ulLnnqC_mqNvxq`@'},
        'travelAdvisory': {
            'speedReadingIntervals': [
                {'startPolylinePointIndex': 0, 'endPolylinePointIndex': 1, 'speed': 'NORMAL'},
                {'startPolylinePointIndex': 1, 'endPolylinePointIndex': 2, 'speed': 'TRAFFIC_JAM'},
            ]
        },
    }
    proc = process_route_response(NAGPUR_ROADS[0], sample_route, '2026-12-12 21:00:00')
    assert proc['delay_sec'] == 300
    assert proc['segments'][0]['color'] == '#22C55E'
    assert proc['segments'][1]['color'] == '#EF4444'


def test_traffic_routes_auth_and_bounds(auth_client):
    fresh_client = up_app.app.test_client()
    assert fresh_client.get('/api/traffic/routes').status_code == 401
    out_of_bounds = auth_client.post(
        '/api/traffic/routes',
        json={'origin': {'lat': 19.076, 'lng': 72.877}, 'destination': {'lat': 19.1, 'lng': 72.9}},
    ).get_json()
    assert out_of_bounds['available'] is False


def test_complaints_api_rbac(auth_client):
    r_list = auth_client.get('/api/complaints')
    assert r_list.status_code == 200
    r_admin = auth_client.post('/api/complaints/1/status', json={'status': 'Resolved'})
    assert r_admin.status_code == 403


def test_reports_json_csv_pdf_exports(auth_client):
    rj = auth_client.get('/api/reports/generate?category=overall&range=7d')
    assert rj.status_code == 200
    assert 'Nagpur' in rj.get_json()['city']

    rc = auth_client.get('/api/reports/export?format=csv&category=air_quality&range=7d')
    assert rc.status_code == 200
    assert 'text/csv' in rc.content_type

    rp = auth_client.get('/api/reports/export?format=pdf&category=traffic&range=7d')
    assert rp.status_code == 200
    assert rp.data[:4] == b'%PDF'


def test_rag_service_and_api(auth_client):
    status = get_rag_status(up_app.DB_PATH)
    assert status['available'] is True
    assert status['indexed_chunks'] >= 5

    ans = answer_with_rag('What is the CPCB AQI classification in Nagpur?', db_path=up_app.DB_PATH, top_k=3)
    assert len(ans['citations']) >= 1
    assert 'data/nagpur_knowledge_base.md' in [c['source'] for c in ans['citations']]

    r_api = auth_client.post('/api/rag/query', json={'query': 'Nagpur Wardha Road traffic'})
    assert r_api.status_code == 200
    assert len(r_api.get_json()['retrieved_chunks']) >= 1


def test_openclaw_bridge_endpoints(auth_client, monkeypatch):
    fresh_client = up_app.app.test_client()
    assert fresh_client.get('/api/openclaw/tools').status_code == 401

    tools_resp = auth_client.get('/api/openclaw/tools')
    assert tools_resp.status_code == 200
    assert len(tools_resp.get_json()['actions']) == 5

    exec_resp = auth_client.post('/api/openclaw/execute', json={'action': 'get_city_metrics'})
    assert exec_resp.status_code == 200
    assert exec_resp.get_json()['city'] == 'Nagpur'

    bad_resp = auth_client.post('/api/openclaw/execute', json={'action': 'invalid_action'})
    assert bad_resp.status_code == 400

    # Verify token-based auth for external OpenClaw agent
    monkeypatch.setenv('OPENCLAW_API_TOKEN', 'test-openclaw-secret')
    tok_resp = fresh_client.get('/api/openclaw/tools', headers={'X-OpenClaw-Token': 'test-openclaw-secret'})
    assert tok_resp.status_code == 200


def test_mcp_stdio_server_protocol():
    messages = [
        {'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {}},
        {'jsonrpc': '2.0', 'id': 2, 'method': 'tools/list'},
        {'jsonrpc': '2.0', 'id': 3, 'method': 'tools/call', 'params': {'name': 'get_nagpur_dashboard_metrics', 'arguments': {}}},
        {'jsonrpc': '2.0', 'id': 4, 'method': 'resources/read', 'params': {'uri': 'urbanpulse://nagpur/knowledge-base'}},
    ]
    payload = '\n'.join(json.dumps(m) for m in messages) + '\n'
    proc = subprocess.run(
        [sys.executable, str(ROOT_DIR / 'mcp_server' / 'urbanpulse_mcp_server.py')],
        input=payload,
        text=True,
        capture_output=True,
        timeout=15,
        check=True,
    )
    responses = [json.loads(line) for line in proc.stdout.strip().splitlines() if line.strip()]
    assert len(responses) == 4
    assert responses[0]['result']['serverInfo']['name'] == 'urbanpulse-nagpur-mcp'
    assert len(responses[1]['result']['tools']) == 6
    assert responses[2]['result']['isError'] is False
    parsed_metrics = json.loads(responses[2]['result']['content'][0]['text'])
    assert parsed_metrics['available'] is True and 'aqi' in parsed_metrics
    assert 'UrbanPulse AI' in responses[3]['result']['contents'][0]['text']
