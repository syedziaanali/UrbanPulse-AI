"""UrbanPulse AI — Model Context Protocol (MCP) stdio JSON-RPC 2.0 Server.

Zero external MCP package dependencies required; implements core MCP protocol
methods over standard input/output (stdio):
- initialize
- notifications/initialized
- tools/list
- tools/call
- resources/list
- resources/read

Run manually or connect from any MCP-compatible client:
    python mcp_server/urbanpulse_mcp_server.py
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from services.google_traffic_service import fetch_road_traffic
from services.nagpur_data import get_analytics_data, get_dashboard_metrics
from services.prediction import generate_nagpur_prediction
from services.rag_service import KB_PATH, answer_with_rag

DB_PATH = BASE_DIR / 'urbanpulse.db'
SERVER_INFO = {'name': 'urbanpulse-nagpur-mcp', 'version': '1.0.0'}
PROTOCOL_VERSION = '2024-11-05'

TOOLS = [
    {
        'name': 'get_nagpur_dashboard_metrics',
        'description': 'Retrieve latest Nagpur Smart City KPI metrics (Traffic, AQI, Waste, Water).',
        'inputSchema': {'type': 'object', 'properties': {}, 'required': []},
    },
    {
        'name': 'get_nagpur_analytics',
        'description': 'Retrieve Nagpur historical analytics time series for today, 7d, or 30d.',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'range': {'type': 'string', 'enum': ['today', '7d', '30d'], 'default': '7d'},
            },
        },
    },
    {
        'name': 'predict_nagpur_parameter',
        'description': 'Run UrbanPulse AI ML forecasting for traffic, air_quality, waste, or water in Nagpur.',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'category': {'type': 'string', 'enum': ['traffic', 'air_quality', 'waste', 'water']},
                'location': {'type': 'string', 'default': 'Nagpur (City-wide)'},
                'horizon': {'type': 'string', 'default': ''},
            },
            'required': ['category'],
        },
    },
    {
        'name': 'query_nagpur_rag',
        'description': 'Retrieve cited Nagpur knowledge base & database context via TF-IDF cosine RAG.',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'query': {'type': 'string'},
                'top_k': {'type': 'integer', 'default': 3},
            },
            'required': ['query'],
        },
    },
    {
        'name': 'get_nagpur_traffic_routes',
        'description': 'Fetch Google Routes API traffic status for major Nagpur corridors (requires GOOGLE_MAPS_API_KEY in .env).',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'road': {'type': 'string', 'default': 'all'},
            },
        },
    },
    {
        'name': 'get_nagpur_complaints_summary',
        'description': 'Get aggregated citizen complaint counts by status for Nagpur (no private user data).',
        'inputSchema': {'type': 'object', 'properties': {}, 'required': []},
    },
]

RESOURCES = [
    {
        'uri': 'urbanpulse://nagpur/metrics/latest',
        'name': 'Latest Nagpur Smart City Metrics',
        'mimeType': 'application/json',
        'description': 'Most recent Nagpur KPI snapshot from the platform dataset.',
    },
    {
        'uri': 'urbanpulse://nagpur/knowledge-base',
        'name': 'Nagpur Smart City Knowledge Base',
        'mimeType': 'text/markdown',
        'description': 'Operational reference documentation used by the RAG pipeline.',
    },
]


def _complaints_summary() -> dict:
    if not DB_PATH.exists():
        return {'total': 0, 'by_status': {}}
    conn = sqlite3.connect(str(DB_PATH))
    try:
        rows = conn.execute('SELECT status, COUNT(*) FROM complaints GROUP BY status').fetchall()
        return {'total': sum(r[1] for r in rows), 'by_status': {r[0]: r[1] for r in rows}}
    except sqlite3.Error:
        return {'total': 0, 'by_status': {}}
    finally:
        conn.close()


def _execute_tool(name: str, arguments: dict) -> dict:
    if name == 'get_nagpur_dashboard_metrics':
        return get_dashboard_metrics()
    if name == 'get_nagpur_analytics':
        return get_analytics_data(range_key=str(arguments.get('range', '7d')))
    if name == 'predict_nagpur_parameter':
        cat = str(arguments.get('category', 'traffic'))
        loc = str(arguments.get('location', 'Nagpur (City-wide)'))
        horizon = str(arguments.get('horizon') or '').strip() or None
        return generate_nagpur_prediction(cat, loc, 7, DB_PATH, user_id=None, horizon_key=horizon)
    if name == 'query_nagpur_rag':
        query = str(arguments.get('query', ''))
        top_k = int(arguments.get('top_k', 3))
        return answer_with_rag(query, db_path=DB_PATH, top_k=top_k)
    if name == 'get_nagpur_traffic_routes':
        return fetch_road_traffic(road_id=str(arguments.get('road', 'all')))
    if name == 'get_nagpur_complaints_summary':
        return _complaints_summary()
    raise ValueError(f'Unknown MCP tool: {name}')


def handle_request(message: dict) -> dict | None:
    """Process one JSON-RPC 2.0 MCP message and return a response dict (or None for notifications)."""
    method = message.get('method', '')
    msg_id = message.get('id')
    params = message.get('params') or {}

    if method == 'notifications/initialized':
        return None

    if method == 'initialize':
        return {
            'jsonrpc': '2.0',
            'id': msg_id,
            'result': {
                'protocolVersion': PROTOCOL_VERSION,
                'capabilities': {'tools': {}, 'resources': {}},
                'serverInfo': SERVER_INFO,
            },
        }

    if method == 'tools/list':
        return {'jsonrpc': '2.0', 'id': msg_id, 'result': {'tools': TOOLS}}

    if method == 'tools/call':
        tool_name = params.get('name', '')
        args = params.get('arguments') or {}
        try:
            output = _execute_tool(tool_name, args)
            return {
                'jsonrpc': '2.0',
                'id': msg_id,
                'result': {
                    'content': [{'type': 'text', 'text': json.dumps(output, indent=2)}],
                    'isError': False,
                },
            }
        except Exception as exc:
            return {
                'jsonrpc': '2.0',
                'id': msg_id,
                'result': {
                    'content': [{'type': 'text', 'text': str(exc)}],
                    'isError': True,
                },
            }

    if method == 'resources/list':
        return {'jsonrpc': '2.0', 'id': msg_id, 'result': {'resources': RESOURCES}}

    if method == 'resources/read':
        uri = params.get('uri', '')
        if uri == 'urbanpulse://nagpur/metrics/latest':
            text = json.dumps(get_dashboard_metrics(), indent=2)
            mime = 'application/json'
        elif uri == 'urbanpulse://nagpur/knowledge-base':
            text = KB_PATH.read_text(encoding='utf-8') if KB_PATH.exists() else ''
            mime = 'text/markdown'
        else:
            return {
                'jsonrpc': '2.0',
                'id': msg_id,
                'error': {'code': -32002, 'message': f'Resource not found: {uri}'},
            }
        return {
            'jsonrpc': '2.0',
            'id': msg_id,
            'result': {'contents': [{'uri': uri, 'mimeType': mime, 'text': text}]},
        }

    return {
        'jsonrpc': '2.0',
        'id': msg_id,
        'error': {'code': -32601, 'message': f'Method not found: {method}'},
    }


def main() -> None:
    """Run line-delimited JSON-RPC 2.0 MCP server loop over stdin/stdout."""
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            resp = {'jsonrpc': '2.0', 'id': None, 'error': {'code': -32700, 'message': 'Parse error'}}
            sys.stdout.write(json.dumps(resp) + '\n')
            sys.stdout.flush()
            continue

        resp = handle_request(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + '\n')
            sys.stdout.flush()


if __name__ == '__main__':
    main()
