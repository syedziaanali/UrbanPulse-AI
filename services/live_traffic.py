"""Real-time Nagpur traffic provider service (Google Routes API + optional ITMS).

Strictly obeys UrbanPulse AI data accuracy rules:
- Never generates random or fake traffic colors.
- Never falls back to synthetic CSV data as "live traffic".
- Keeps server-side API keys strictly in environment variables.
- Implements TTL caching and refresh cooldown to respect provider quotas.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime

NAGPUR_CENTER = {'lat': 21.1458, 'lng': 79.0882}

# Key Nagpur corridors for optional Google Routes API TRAFFIC_AWARE queries
NAGPUR_CORRIDORS = [
    {
        'id': 'sitabuldi_station',
        'name': 'Sitabuldi Variety Square → Nagpur Railway Station',
        'origin': {'lat': 21.1449, 'lng': 79.0825},
        'destination': {'lat': 21.1516, 'lng': 79.0906},
    },
    {
        'id': 'wardha_road_ajni',
        'name': 'Wardha Road (Ajni Square → Somalwada)',
        'origin': {'lat': 21.1249, 'lng': 79.0772},
        'destination': {'lat': 21.1008, 'lng': 79.0697},
    },
    {
        'id': 'amravati_road',
        'name': 'Amravati Road (Ravi Nagar → Seminary Hills)',
        'origin': {'lat': 21.1544, 'lng': 79.0512},
        'destination': {'lat': 21.1602, 'lng': 79.0685},
    },
    {
        'id': 'central_avenue',
        'name': 'Central Avenue (Agrasen Chowk → Gandhibagh)',
        'origin': {'lat': 21.1502, 'lng': 79.1045},
        'destination': {'lat': 21.1515, 'lng': 79.1156},
    },
    {
        'id': 'sadar_kingsway',
        'name': 'Sadar Kingsway → Civil Lines',
        'origin': {'lat': 21.1612, 'lng': 79.0812},
        'destination': {'lat': 21.1494, 'lng': 79.0793},
    },
]

# In-memory cache: TTL 180s, manual refresh cooldown 30s
_CACHE: dict = {'timestamp': 0.0, 'payload': None}
CACHE_TTL_SECONDS = 180
REFRESH_COOLDOWN_SECONDS = 30


def _decode_polyline(encoded: str) -> list[list[float]]:
    """Decode Google encoded polyline string into [[lat, lng], ...]."""
    points: list[list[float]] = []
    index = 0
    lat = 0
    lng = 0
    length = len(encoded)
    while index < length:
        shift = 0
        result = 0
        while True:
            b = ord(encoded[index]) - 63
            index += 1
            result |= (b & 0x1F) << shift
            shift += 5
            if b < 0x20:
                break
        dlat = ~(result >> 1) if (result & 1) else (result >> 1)
        lat += dlat

        shift = 0
        result = 0
        while True:
            b = ord(encoded[index]) - 63
            index += 1
            result |= (b & 0x1F) << shift
            shift += 5
            if b < 0x20:
                break
        dlng = ~(result >> 1) if (result & 1) else (result >> 1)
        lng += dlng
        points.append([lat / 1e5, lng / 1e5])
    return points


def _parse_duration_seconds(value: str | None) -> int | None:
    if not value:
        return None
    s = str(value).strip()
    if s.endswith('s'):
        try:
            return int(float(s[:-1]))
        except ValueError:
            return None
    return None


def _map_speed_reading(speed_label: str) -> tuple[str, str]:
    """Map Google Routes API speedReadingIntervals to display condition and color."""
    code = (speed_label or '').upper()
    if code == 'NORMAL':
        return 'Smooth', '#22C55E'
    if code == 'SLOW':
        return 'Moderate', '#F59E0B'
    if code == 'TRAFFIC_JAM':
        return 'Very Heavy', '#EF4444'
    return 'Unknown', '#94A3B8'


def _fetch_google_route(corridor: dict, api_key: str) -> dict | None:
    """Query Google Routes API v2 for a single Nagpur corridor."""
    url = 'https://routes.googleapis.com/directions/v2:computeRoutes'
    body = {
        'origin': {'location': {'latLng': {'latitude': corridor['origin']['lat'], 'longitude': corridor['origin']['lng']}}},
        'destination': {'location': {'latLng': {'latitude': corridor['destination']['lat'], 'longitude': corridor['destination']['lng']}}},
        'travelMode': 'DRIVE',
        'routingPreference': 'TRAFFIC_AWARE_OPTIMAL',
        'extraComputations': ['TRAFFIC_ON_POLYLINE'],
        'computeAlternativeRoutes': False,
    }
    headers = {
        'Content-Type': 'application/json',
        'X-Goog-Api-Key': api_key,
        'X-Goog-FieldMask': (
            'routes.duration,'
            'routes.staticDuration,'
            'routes.distanceMeters,'
            'routes.polyline.encodedPolyline,'
            'routes.travelAdvisory.speedReadingIntervals'
        ),
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode('utf-8'),
        headers=headers,
        method='POST',
    )
    try:
        with urllib.request.urlopen(req, timeout=6.0) as resp:
            data = json.loads(resp.read().decode('utf-8'))
    except (urllib.error.URLError, TimeoutError, ValueError):
        return None

    routes = data.get('routes') or []
    if not routes:
        return None

    route = routes[0]
    dur_s = _parse_duration_seconds(route.get('duration'))
    static_s = _parse_duration_seconds(route.get('staticDuration'))
    delay_s = (dur_s - static_s) if (dur_s is not None and static_s is not None) else None

    encoded_poly = (route.get('polyline') or {}).get('encodedPolyline') or ''
    coords = _decode_polyline(encoded_poly) if encoded_poly else []

    intervals_raw = (route.get('travelAdvisory') or {}).get('speedReadingIntervals') or []
    segments = []
    worst_rank = -1
    overall_condition = 'Unknown'
    overall_color = '#94A3B8'
    rank_map = {'Smooth': 0, 'Moderate': 1, 'Heavy': 2, 'Very Heavy': 3}

    for iv in intervals_raw:
        s_idx = int(iv.get('startPolylinePointIndex', 0))
        e_idx = int(iv.get('endPolylinePointIndex', len(coords) - 1))
        cond, col = _map_speed_reading(iv.get('speed'))
        if coords and 0 <= s_idx < len(coords):
            sub_coords = coords[s_idx : min(e_idx + 1, len(coords))]
            if len(sub_coords) >= 2:
                segments.append({'coords': sub_coords, 'condition': cond, 'color': col})
        r = rank_map.get(cond, -1)
        if r > worst_rank:
            worst_rank = r
            overall_condition = cond
            overall_color = col

    # Derive condition from delay ratio only when speedReadingIntervals are absent
    if overall_condition == 'Unknown' and dur_s and static_s and static_s > 0:
        ratio = dur_s / static_s
        if ratio <= 1.15:
            overall_condition, overall_color = 'Smooth', '#22C55E'
        elif ratio <= 1.35:
            overall_condition, overall_color = 'Moderate', '#F59E0B'
        elif ratio <= 1.6:
            overall_condition, overall_color = 'Heavy', '#F97316'
        else:
            overall_condition, overall_color = 'Very Heavy', '#EF4444'

    return {
        'id': corridor['id'],
        'name': corridor['name'],
        'condition': overall_condition,
        'color': overall_color,
        'current_duration_sec': dur_s,
        'normal_duration_sec': static_s,
        'delay_sec': max(0, delay_s) if delay_s is not None else None,
        'distance_meters': route.get('distanceMeters'),
        'coords': coords,
        'segments': segments,
        'source': 'Google Routes API (TRAFFIC_AWARE_OPTIMAL)',
    }


def _check_nagpur_itms() -> dict:
    itms_url = (os.environ.get('NAGPUR_ITMS_API_URL') or '').strip()
    if not itms_url:
        return {'configured': False, 'available': False, 'message': 'Authorized Nagpur ITMS endpoint not configured.'}
    try:
        req = urllib.request.Request(itms_url, headers={'User-Agent': 'UrbanPulseAI/1.0'})
        with urllib.request.urlopen(req, timeout=4.0) as resp:
            if resp.status == 200:
                return {'configured': True, 'available': True, 'source': 'Nagpur ITMS'}
    except (urllib.error.URLError, TimeoutError, ValueError):
        pass
    return {'configured': True, 'available': False, 'message': 'Configured Nagpur ITMS feed is unreachable.'}


def get_google_maps_js_key() -> str:
    """Return ONLY the browser-restricted Google Maps JS API key if configured."""
    key = (os.environ.get('GOOGLE_MAPS_JS_API_KEY') or '').strip()
    if not key or key.startswith('your_'):
        return ''
    return key


def get_live_nagpur_traffic(force_refresh: bool = False) -> dict:
    """Fetch cached real-time Nagpur traffic from Google Routes API (never synthetic)."""
    now = time.time()
    cached = _CACHE.get('payload')
    age = now - float(_CACHE.get('timestamp', 0.0))

    if cached is not None:
        if not force_refresh and age < CACHE_TTL_SECONDS:
            return cached
        if force_refresh and age < REFRESH_COOLDOWN_SECONDS:
            return cached

    js_key_configured = bool(get_google_maps_js_key())
    routes_key = (os.environ.get('GOOGLE_ROUTES_API_KEY') or '').strip()
    if routes_key.startswith('your_'):
        routes_key = ''
    itms_status = _check_nagpur_itms()

    provider_status = {
        'google_traffic_layer_configured': js_key_configured,
        'google_routes_api_configured': bool(routes_key),
        'nagpur_itms': itms_status,
    }

    now_iso = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    if not routes_key:
        payload = {
            'available': False,
            'city': 'Nagpur',
            'center': NAGPUR_CENTER,
            'source': 'Google Maps TrafficLayer' if js_key_configured else 'OpenStreetMap (No Live Traffic Feed)',
            'last_updated': None,
            'message': (
                'Google Maps TrafficLayer active; configure GOOGLE_ROUTES_API_KEY for route-level travel time & delay details.'
                if js_key_configured
                else 'Live traffic data currently unavailable for this road or area.'
            ),
            'providers': provider_status,
            'corridors': [],
        }
        _CACHE['timestamp'] = now
        _CACHE['payload'] = payload
        return payload

    corridors = []
    for c in NAGPUR_CORRIDORS:
        res = _fetch_google_route(c, routes_key)
        if res is not None:
            corridors.append(res)

    if not corridors:
        payload = {
            'available': False,
            'city': 'Nagpur',
            'center': NAGPUR_CENTER,
            'source': 'Google Routes API',
            'last_updated': None,
            'message': 'Live traffic data currently unavailable for this road or area. (Check Google Maps billing / Routes API access.)',
            'providers': provider_status,
            'corridors': [],
        }
    else:
        payload = {
            'available': True,
            'city': 'Nagpur',
            'center': NAGPUR_CENTER,
            'source': 'Google Routes API (TRAFFIC_AWARE_OPTIMAL)',
            'last_updated': now_iso,
            'message': f'Live traffic retrieved for {len(corridors)} Nagpur corridors.',
            'providers': provider_status,
            'corridors': corridors,
        }

    _CACHE['timestamp'] = now
    _CACHE['payload'] = payload
    return payload
