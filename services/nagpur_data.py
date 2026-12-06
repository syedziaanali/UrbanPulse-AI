"""Modular Nagpur data service reading data/nagpur_metrics.csv and optional live APIs.

Primary dataset: data/nagpur_metrics.csv (date, city, state, location_scope,
metric, value, unit, data_type, source, is_real_data, status).
Also supports live data.gov.in AQI and TomTom Traffic APIs when configured.
"""

import csv
import json
import os
import sqlite3
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / 'urbanpulse.db'
METRICS_CSV_PATH = BASE_DIR / 'data' / 'nagpur_metrics.csv'
DEFAULT_RESOURCE_ID = '3b01bcb8-0b14-4abf-b6f2-c1bfd384ba69'
DEFAULT_CITY = 'Nagpur'

NAGPUR_TRAFFIC_CORRIDORS = [
    {'name': 'Sitabuldi Variety Square', 'lat': 21.1458, 'lon': 79.0882},
    {'name': 'Wardha Road - Ajni Square', 'lat': 21.1249, 'lon': 79.0772},
    {'name': 'Amravati Road - Ravi Nagar', 'lat': 21.1544, 'lon': 79.0512},
    {'name': 'Central Avenue - Agrasen Chowk', 'lat': 21.1502, 'lon': 79.1045},
    {'name': 'Sadar Kingsway', 'lat': 21.1586, 'lon': 79.0825},
]


def _get_db_path() -> Path:
    return Path(os.environ.get('URBANPULSE_DB_PATH', str(DEFAULT_DB_PATH)))


def init_history_tables(db_path: Path | None = None) -> None:
    """Create historical analytics tables in SQLite if they do not exist."""
    target = db_path or _get_db_path()
    conn = sqlite3.connect(str(target))
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS air_quality_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            city TEXT NOT NULL,
            station TEXT NOT NULL,
            latitude REAL,
            longitude REAL,
            pollutant_id TEXT NOT NULL,
            pollutant_avg REAL NOT NULL,
            pollutant_min REAL,
            pollutant_max REAL,
            aqi INTEGER NOT NULL,
            aqi_status TEXT NOT NULL,
            source TEXT NOT NULL,
            recorded_at TEXT NOT NULL,
            fetched_at TEXT NOT NULL,
            UNIQUE(station, pollutant_id, recorded_at)
        );

        CREATE TABLE IF NOT EXISTS traffic_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            corridor_name TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            current_speed REAL NOT NULL,
            free_flow_speed REAL NOT NULL,
            congestion_level TEXT NOT NULL,
            color TEXT NOT NULL,
            source TEXT NOT NULL,
            recorded_at TEXT NOT NULL
        );
        """
    )
    conn.commit()
    conn.close()


def _fetch_json(url: str, timeout: float = 5.0) -> dict | None:
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'UrbanPulseAI/1.0'})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode('utf-8'))
    except (urllib.error.URLError, TimeoutError, ValueError):
        return None


def _parse_float(value) -> float | None:
    try:
        if value is None or str(value).strip().upper() == 'NA':
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def classify_cpcb_aqi(aqi_value: float) -> str:
    if aqi_value <= 50:
        return 'Good Air Quality'
    if aqi_value <= 100:
        return 'Satisfactory'
    if aqi_value <= 200:
        return 'Moderate Air Quality'
    if aqi_value <= 300:
        return 'Poor Air Quality'
    return 'Very Poor Air Quality'


def load_nagpur_metrics_csv(csv_path: Path | None = None) -> list[dict]:
    """Load Nagpur rows from data/nagpur_metrics.csv sorted chronologically."""
    path = csv_path or METRICS_CSV_PATH
    if not path.exists():
        return []

    rows = []
    with path.open('r', encoding='utf-8-sig', newline='') as fh:
        for row in csv.DictReader(fh):
            if (row.get('city') or '').strip().lower() != 'nagpur':
                continue
            val = _parse_float(row.get('value'))
            if val is None:
                continue
            rows.append(
                {
                    'date': (row.get('date') or '').strip(),
                    'city': 'Nagpur',
                    'state': (row.get('state') or 'Maharashtra').strip(),
                    'location_scope': (row.get('location_scope') or '').strip(),
                    'metric': (row.get('metric') or '').strip(),
                    'value': val,
                    'unit': (row.get('unit') or '').strip(),
                    'data_type': (row.get('data_type') or '').strip(),
                    'source': (row.get('source') or 'CSV Dataset').strip(),
                    'is_real_data': (row.get('is_real_data') or '').strip(),
                    'status': (row.get('status') or '').strip(),
                }
            )
    rows.sort(key=lambda r: r['date'])
    return rows


def get_dashboard_metrics(csv_path: Path | None = None) -> dict:
    """Return latest Nagpur KPI values, deltas, and 7-day series for Dashboard."""
    rows = load_nagpur_metrics_csv(csv_path)
    if not rows:
        return {'available': False}

    by_metric: dict[str, list[dict]] = {}
    for r in rows:
        by_metric.setdefault(r['metric'], []).append(r)

    def _extract(metric_key: str):
        series = by_metric.get(metric_key, [])
        if not series:
            return None
        latest = series[-1]
        prev = series[-2] if len(series) >= 2 else latest
        last7 = series[-7:]
        delta = round(latest['value'] - prev['value'], 1)
        day_labels = []
        for item in last7:
            try:
                day_labels.append(datetime.strptime(item['date'], '%Y-%m-%d').strftime('%a'))
            except ValueError:
                day_labels.append(item['date'])
        return {
            'latest': latest['value'],
            'prev': prev['value'],
            'delta': delta,
            'unit': latest['unit'],
            'date': latest['date'],
            'source': f"{latest['source']} ({latest['status']})" if latest['status'] else latest['source'],
            'last7_values': [item['value'] for item in last7],
            'last7_labels': day_labels,
        }

    traffic = _extract('traffic_congestion_index')
    aqi = _extract('air_quality_aqi')
    waste = _extract('waste_collected')
    water = _extract('water_consumption')

    traffic_delta_txt = 'No change vs yesterday'
    if traffic:
        if traffic['delta'] > 0:
            traffic_delta_txt = f"\u2191 {abs(traffic['delta'])} vs yesterday"
        elif traffic['delta'] < 0:
            traffic_delta_txt = f"\u2193 {abs(traffic['delta'])} vs yesterday"

    aqi_val = round(aqi['latest']) if aqi else 0
    return {
        'available': True,
        'date': (aqi or traffic or waste or water)['date'],
        'source': (aqi or traffic or waste or water)['source'],
        'traffic': {
            'value': round(traffic['latest']) if traffic else 0,
            'display': f"{round(traffic['latest'])}%" if traffic else 'N/A',
            'delta_text': traffic_delta_txt,
            'sparkline': traffic['last7_values'] if traffic else [],
            'labels': traffic['last7_labels'] if traffic else [],
        },
        'aqi': {
            'value': aqi_val,
            'display': str(aqi_val) if aqi else 'N/A',
            'status': classify_cpcb_aqi(aqi_val) if aqi else 'Unavailable',
            'sparkline': aqi['last7_values'] if aqi else [],
        },
        'waste': {
            'value': waste['latest'] if waste else 0,
            'display': f"{waste['latest']:.1f} t" if waste else 'N/A',
            'status': 'tonnes/day',
            'sparkline': waste['last7_values'] if waste else [],
        },
        'water': {
            'value': water['latest'] if water else 0,
            'display': f"{water['latest']:.1f} ML" if water else 'N/A',
            'status': 'ML/day',
            'sparkline': water['last7_values'] if water else [],
        },
    }


def fetch_and_store_nagpur_aqi(db_path: Path | None = None) -> dict:
    """Return Nagpur AQI stations from data.gov.in if configured, else CSV summary."""
    target = db_path or _get_db_path()
    init_history_tables(target)

    city = (os.environ.get('DATA_GOV_IN_CITY') or DEFAULT_CITY).strip()
    resource_id = (
        os.environ.get('DATA_GOV_IN_RESOURCE_ID') or DEFAULT_RESOURCE_ID
    ).strip()
    api_key = (os.environ.get('DATA_GOV_IN_API_KEY') or '').strip()

    if api_key and api_key != 'your_data_gov_in_api_key_here':
        params = urllib.parse.urlencode(
            {
                'api-key': api_key,
                'format': 'json',
                'limit': '50',
                'filters[city]': city,
            }
        )
        url = f'https://api.data.gov.in/resource/{resource_id}?{params}'
        payload = _fetch_json(url)
        records = (payload or {}).get('records') or []
        station_map: dict[str, dict] = {}
        for rec in records:
            if (rec.get('city') or '').strip().lower() != 'nagpur':
                continue
            station_name = (rec.get('station') or 'Nagpur Station').strip()
            pid = (rec.get('pollutant_id') or '').strip()
            avg_val = _parse_float(rec.get('pollutant_avg'))
            if not pid or avg_val is None:
                continue
            station_map.setdefault(
                station_name,
                {
                    'station': station_name,
                    'latitude': _parse_float(rec.get('latitude')),
                    'longitude': _parse_float(rec.get('longitude')),
                    'last_update': rec.get('last_update') or '',
                    'pollutants': {},
                },
            )['pollutants'][pid] = avg_val

        if station_map:
            stations_out = []
            for st in station_map.values():
                dom = round(max(st['pollutants'].values()))
                stations_out.append(
                    {
                        'station': st['station'],
                        'latitude': st['latitude'],
                        'longitude': st['longitude'],
                        'aqi': dom,
                        'aqi_status': classify_cpcb_aqi(dom),
                        'pollutants': st['pollutants'],
                        'last_update': st['last_update'],
                        'source': 'data.gov.in (CPCB)',
                    }
                )
            overall = max(s['aqi'] for s in stations_out)
            return {
                'available': True,
                'city': city,
                'source': 'data.gov.in (CPCB)',
                'last_updated': stations_out[0]['last_update'],
                'aqi': overall,
                'aqi_status': classify_cpcb_aqi(overall),
                'stations': stations_out,
            }

    # Fallback to Nagpur CSV city-wide reading
    dash = get_dashboard_metrics()
    if dash.get('available'):
        return {
            'available': True,
            'city': 'Nagpur',
            'source': dash['source'],
            'last_updated': dash['date'],
            'aqi': dash['aqi']['value'],
            'aqi_status': dash['aqi']['status'],
            'stations': [
                {
                    'station': 'Nagpur (City-wide sample)',
                    'latitude': 21.1458,
                    'longitude': 79.0882,
                    'aqi': dash['aqi']['value'],
                    'aqi_status': dash['aqi']['status'],
                    'pollutants': {'AQI': dash['aqi']['value']},
                    'last_update': dash['date'],
                    'source': dash['source'],
                }
            ],
        }

    return {
        'available': False,
        'city': city,
        'source': 'data.gov.in (CPCB)',
        'last_updated': None,
        'stations': [],
        'message': 'Data Currently Unavailable',
    }


def fetch_and_store_nagpur_traffic(db_path: Path | None = None) -> dict:
    """Return live Nagpur traffic flow if TOMTOM_API_KEY is set, else CSV city-wide index."""
    tomtom_key = (os.environ.get('TOMTOM_API_KEY') or '').strip()
    if tomtom_key:
        corridors = []
        now_iso = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        for item in NAGPUR_TRAFFIC_CORRIDORS:
            url = (
                'https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/10/json?'
                + urllib.parse.urlencode(
                    {'point': f"{item['lat']},{item['lon']}", 'key': tomtom_key}
                )
            )
            data = _fetch_json(url)
            seg = (data or {}).get('flowSegmentData')
            if not seg:
                continue
            cur_speed = float(seg.get('currentSpeed', 0))
            free_speed = max(float(seg.get('freeFlowSpeed', 1)), 1.0)
            ratio = cur_speed / free_speed
            if ratio >= 0.75:
                level, color = 'Smooth', '#22C55E'
            elif ratio >= 0.45:
                level, color = 'Moderate', '#F59E0B'
            else:
                level, color = 'Heavy', '#EF4444'
            coords = [
                [pt['latitude'], pt['longitude']]
                for pt in (seg.get('coordinates') or {}).get('coordinate', [])
                if 'latitude' in pt and 'longitude' in pt
            ]
            corridors.append(
                {
                    'name': item['name'],
                    'latitude': item['lat'],
                    'longitude': item['lon'],
                    'current_speed': round(cur_speed, 1),
                    'free_flow_speed': round(free_speed, 1),
                    'congestion_level': level,
                    'color': color,
                    'coordinates': coords,
                    'source': 'TomTom Traffic API',
                    'last_update': now_iso,
                }
            )
        if corridors:
            return {
                'available': True,
                'city': 'Nagpur',
                'source': 'TomTom Traffic API',
                'last_updated': now_iso,
                'corridors': corridors,
            }

    dash = get_dashboard_metrics()
    if dash.get('available'):
        idx = dash['traffic']['value']
        level, color = (
            ('Smooth', '#22C55E')
            if idx < 45
            else ('Moderate', '#F59E0B')
            if idx < 70
            else ('Heavy', '#EF4444')
        )
        return {
            'available': True,
            'city': 'Nagpur',
            'source': dash['source'],
            'last_updated': dash['date'],
            'corridors': [
                {
                    'name': 'Nagpur City-wide Traffic Index',
                    'latitude': 21.1458,
                    'longitude': 79.0882,
                    'current_speed': idx,
                    'free_flow_speed': 100,
                    'congestion_level': f'{level} (Index {idx}/100)',
                    'color': color,
                    'coordinates': [],
                    'source': dash['source'],
                    'last_update': dash['date'],
                }
            ],
        }

    return {
        'available': False,
        'city': 'Nagpur',
        'source': 'TomTom Traffic API',
        'last_updated': None,
        'corridors': [],
        'message': 'Data Currently Unavailable',
    }


def get_city_map_data(db_path: Path | None = None) -> dict:
    """Aggregate Nagpur geospatial layers from live APIs and data/nagpur_metrics.csv."""
    dash = get_dashboard_metrics()

    waste_layer = {
        'available': False,
        'city': 'Nagpur',
        'source': 'Nagpur Municipal Dataset',
        'last_updated': None,
        'records': [],
        'message': 'Data Currently Unavailable',
    }
    water_layer = {
        'available': False,
        'city': 'Nagpur',
        'source': 'Nagpur Municipal Dataset',
        'last_updated': None,
        'records': [],
        'message': 'Data Currently Unavailable',
    }

    if dash.get('available'):
        waste_layer = {
            'available': True,
            'city': 'Nagpur',
            'source': dash['source'],
            'last_updated': dash['date'],
            'records': [
                {
                    'zone_name': 'Nagpur (City-wide sample)',
                    'latitude': 21.1408,
                    'longitude': 79.0815,
                    'collection_pct': dash['waste']['value'],
                    'unit': 'tonnes/day',
                    'status': f"{dash['waste']['value']} tonnes/day",
                    'source': dash['source'],
                    'recorded_at': dash['date'],
                }
            ],
        }
        water_layer = {
            'available': True,
            'city': 'Nagpur',
            'source': dash['source'],
            'last_updated': dash['date'],
            'records': [
                {
                    'zone_name': 'Nagpur (City-wide sample)',
                    'latitude': 21.1508,
                    'longitude': 79.0945,
                    'consumption_mld': dash['water']['value'],
                    'pressure_status': f"{dash['water']['value']} ML/day",
                    'source': dash['source'],
                    'recorded_at': dash['date'],
                }
            ],
        }

    return {
        'city': 'Nagpur',
        'center': [21.1458, 79.0882],
        'traffic': fetch_and_store_nagpur_traffic(db_path),
        'air_quality': fetch_and_store_nagpur_aqi(db_path),
        'waste': waste_layer,
        'water': water_layer,
    }


def _resolve_date_bounds(
    range_key: str,
    start_date: str | None,
    end_date: str | None,
    latest_csv_date: str,
) -> tuple[str, str]:
    anchor = datetime.strptime(latest_csv_date, '%Y-%m-%d')

    if range_key == 'today':
        return latest_csv_date, latest_csv_date
    if range_key == '30d':
        start = (anchor - timedelta(days=29)).strftime('%Y-%m-%d')
        return start, latest_csv_date
    if range_key == 'custom' and start_date and end_date:
        return start_date, end_date

    start = (anchor - timedelta(days=6)).strftime('%Y-%m-%d')
    return start, latest_csv_date


def get_analytics_data(
    range_key: str = '7d',
    start_date: str | None = None,
    end_date: str | None = None,
    db_path: Path | None = None,
) -> dict:
    """Query Nagpur analytics strictly from data/nagpur_metrics.csv for the selected date range."""
    rows = load_nagpur_metrics_csv()
    if not rows:
        unavailable = {
            'available': False,
            'message': 'Data Currently Unavailable',
            'source': 'nagpur_metrics.csv',
            'last_updated': None,
        }
        return {
            'city': 'Nagpur',
            'range': range_key,
            'traffic': unavailable,
            'air_quality': unavailable,
            'waste': unavailable,
            'water': unavailable,
        }

    latest_date = rows[-1]['date']
    start_bound, end_bound = _resolve_date_bounds(
        range_key, start_date, end_date, latest_date
    )

    filtered = [r for r in rows if start_bound <= r['date'] <= end_bound]

    def _build_series(metric_key: str, unit_suffix: str, status_fn=None):
        items = [r for r in filtered if r['metric'] == metric_key]
        if not items:
            return {
                'available': False,
                'message': 'Data Currently Unavailable',
                'source': rows[-1]['source'],
                'last_updated': None,
            }
        latest = items[-1]
        status_text = (
            status_fn(latest['value'])
            if status_fn
            else f"{latest['unit']} ({latest['status']})"
        )
        return {
            'available': True,
            'value': f"{latest['value']}{unit_suffix}",
            'status': status_text,
            'source': f"{latest['source']} ({latest['status']})",
            'last_updated': latest['date'],
            'labels': [r['date'] for r in items],
            'values': [r['value'] for r in items],
        }

    aqi_items = [r for r in filtered if r['metric'] == 'air_quality_aqi']
    if aqi_items:
        latest_aqi = aqi_items[-1]
        air_quality_out = {
            'available': True,
            'value': f"{round(latest_aqi['value'])} AQI",
            'status': classify_cpcb_aqi(latest_aqi['value']),
            'source': f"{latest_aqi['source']} ({latest_aqi['status']})",
            'last_updated': latest_aqi['date'],
            'labels': [r['date'] for r in aqi_items],
            'aqi': [r['value'] for r in aqi_items],
            'pm25': [],
            'pm10': [],
        }
    else:
        air_quality_out = {
            'available': False,
            'message': 'Data Currently Unavailable',
            'source': rows[-1]['source'],
            'last_updated': None,
        }

    return {
        'city': 'Nagpur',
        'range': range_key,
        'start_bound': start_bound,
        'end_bound': end_bound,
        'traffic': _build_series(
            'traffic_congestion_index',
            '%',
            lambda v: 'Smooth' if v < 45 else 'Moderate' if v < 70 else 'Heavy',
        ),
        'air_quality': air_quality_out,
        'waste': _build_series('waste_collected', ' t'),
        'water': _build_series('water_consumption', ' ML'),
    }
