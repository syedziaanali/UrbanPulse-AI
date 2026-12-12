"""Google Routes API traffic service for major roads in Nagpur, Maharashtra.

Reads GOOGLE_MAPS_API_KEY from .env (never exposed to browser JS).
Uses Google Routes API v2 computeRoutes with:
- travelMode: DRIVE
- routingPreference: TRAFFIC_AWARE
- extraComputations: ["TRAFFIC_ON_POLYLINE"]
- polylineQuality: HIGH_QUALITY

Color mapping strictly follows speedReadingIntervals returned by Google:
- NORMAL      -> #22C55E (Green)
- SLOW        -> #F97316 (Orange)
- TRAFFIC_JAM -> #EF4444 (Red)
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime

NAGPUR_CENTER = {'lat': 21.1458, 'lng': 79.0882}

# Major Nagpur roads with verified start/end coordinates (Maharashtra, India)
NAGPUR_ROADS = [
    {
        'id': 'wardha_road',
        'name': 'Wardha Road',
        'corridor_label': 'Ajni Square → Airport South (Wardha Rd)',
        'origin': {'lat': 21.1249, 'lng': 79.0772},
        'destination': {'lat': 21.0815, 'lng': 79.0558},
    },
    {
        'id': 'central_avenue',
        'name': 'Central Avenue Road',
        'corridor_label': 'Variety Square → Agrasen Chowk / Gandhibagh',
        'origin': {'lat': 21.1458, 'lng': 79.0824},
        'destination': {'lat': 21.1516, 'lng': 79.1157},
    },
    {
        'id': 'hingna_road',
        'name': 'Hingna Road',
        'corridor_label': 'Ambazari T-Point → Hingna MIDC',
        'origin': {'lat': 21.1292, 'lng': 79.0439},
        'destination': {'lat': 21.1023, 'lng': 78.9839},
    },
    {
        'id': 'kamptee_road',
        'name': 'Kamptee Road',
        'corridor_label': 'LIC Square → Automotive Square',
        'origin': {'lat': 21.1563, 'lng': 79.0848},
        'destination': {'lat': 21.1869, 'lng': 79.1128},
    },
    {
        'id': 'amravati_road',
        'name': 'Amravati Road',
        'corridor_label': 'Variety Square → Wadi (Amravati Rd)',
        'origin': {'lat': 21.1458, 'lng': 79.0824},
        'destination': {'lat': 21.1539, 'lng': 79.0056},
    },
    {
        'id': 'ring_road',
        'name': 'Nagpur Ring Road',
        'corridor_label': 'Chinchbhavan (Wardha Rd) → Mankapur',
        'origin': {'lat': 21.1008, 'lng': 79.0697},
        'destination': {'lat': 21.1795, 'lng': 79.0725},
    },
]

NAGPUR_ROAD_MAP = {r['id']: r for r in NAGPUR_ROADS}

# Strict Nagpur bounding box guard for any custom coordinate request
NAGPUR_BOUNDS = {'min_lat': 20.95, 'max_lat': 21.30, 'min_lng': 78.90, 'max_lng': 79.28}

_ROUTE_CACHE: dict[str, dict] = {}
CACHE_TTL_SECONDS = 180
REFRESH_COOLDOWN_SECONDS = 30

TRAFFIC_COLORS = {
    'NORMAL': ('Normal', '#22C55E'),
    'SLOW': ('Slow', '#F97316'),
    'TRAFFIC_JAM': ('Traffic Jam', '#EF4444'),
}


def get_api_key() -> str:
    """Read GOOGLE_MAPS_API_KEY (or fallback GOOGLE_ROUTES_API_KEY) from environment."""
    for name in ('GOOGLE_MAPS_API_KEY', 'GOOGLE_ROUTES_API_KEY'):
        val = (os.environ.get(name) or '').strip()
        if val and not val.startswith(('YOUR_', 'your_')):
            return val
    return ''


def decode_polyline(encoded: str) -> list[list[float]]:
    """Decode Google encoded polyline into [[lat, lng], ...] pairs."""
    if not encoded:
        return []
    points: list[list[float]] = []
    index = 0
    lat = 0
    lng = 0
    length = len(encoded)
    while index < length:
        shift = 0
        result = 0
        while index < length:
            b = ord(encoded[index]) - 63
            index += 1
            result |= (b & 0x1F) << shift
            shift += 5
            if b < 0x20:
                break
        lat += ~(result >> 1) if (result & 1) else (result >> 1)

        shift = 0
        result = 0
        while index < length:
            b = ord(encoded[index]) - 63
            index += 1
            result |= (b & 0x1F) << shift
            shift += 5
            if b < 0x20:
                break
        lng += ~(result >> 1) if (result & 1) else (result >> 1)
        points.append([round(lat / 1e5, 6), round(lng / 1e5, 6)])
    return points


def _parse_duration_seconds(value: str | None) -> int | None:
    if not value:
        return None
    s = str(value).strip()
    if s.endswith('s'):
        try:
            return int(round(float(s[:-1])))
        except ValueError:
            return None
    return None


def _in_nagpur_bounds(lat: float, lng: float) -> bool:
    return (
        NAGPUR_BOUNDS['min_lat'] <= lat <= NAGPUR_BOUNDS['max_lat']
        and NAGPUR_BOUNDS['min_lng'] <= lng <= NAGPUR_BOUNDS['max_lng']
    )


def process_route_response(road_meta: dict, route: dict, fetched_at: str) -> dict:
    """Decode polyline and map speedReadingIntervals to Leaflet-ready segments."""
    dur_sec = _parse_duration_seconds(route.get('duration'))
    static_sec = _parse_duration_seconds(route.get('staticDuration'))
    delay_sec = max(0, dur_sec - static_sec) if (dur_sec is not None and static_sec is not None) else None

    encoded = (route.get('polyline') or {}).get('encodedPolyline') or ''
    coords = decode_polyline(encoded)
    intervals = (route.get('travelAdvisory') or {}).get('speedReadingIntervals') or []

    segments = []
    worst_rank = -1
    rank_order = {'NORMAL': 0, 'SLOW': 1, 'TRAFFIC_JAM': 2}
    overall_speed = None

    for iv in intervals:
        raw_speed = str(iv.get('speed') or '').upper()
        if raw_speed not in TRAFFIC_COLORS:
            continue
        start_idx = int(iv.get('startPolylinePointIndex', 0))
        end_idx = int(iv.get('endPolylinePointIndex', max(0, len(coords) - 1)))
        if not coords or start_idx >= len(coords):
            continue
        sub_coords = coords[max(0, start_idx) : min(end_idx + 1, len(coords))]
        if len(sub_coords) < 2:
            continue
        label, color = TRAFFIC_COLORS[raw_speed]
        segments.append(
            {
                'coords': sub_coords,
                'speed': raw_speed,
                'status': label,
                'color': color,
            }
        )
        r = rank_order[raw_speed]
        if r > worst_rank:
            worst_rank = r
            overall_speed = raw_speed

    if overall_speed in TRAFFIC_COLORS:
        overall_status, overall_color = TRAFFIC_COLORS[overall_speed]
        traffic_available = True
    else:
        overall_status, overall_color = 'Unavailable', '#94A3B8'
        traffic_available = False

    return {
        'id': road_meta['id'],
        'name': road_meta['name'],
        'corridor_label': road_meta.get('corridor_label') or road_meta['name'],
        'available': True,
        'traffic_available': traffic_available,
        'status': overall_status,
        'speed_category': overall_speed or 'UNKNOWN',
        'color': overall_color,
        'duration_sec': dur_sec,
        'static_duration_sec': static_sec,
        'delay_sec': delay_sec,
        'distance_meters': route.get('distanceMeters'),
        'coords': coords,
        'segments': segments,
        'source': 'Google Routes API',
        'fetched_at': fetched_at,
        'cached': False,
    }


def _call_google_routes_api(origin: dict, destination: dict, api_key: str) -> tuple[dict | None, str | None]:
    url = 'https://routes.googleapis.com/directions/v2:computeRoutes'
    payload = {
        'origin': {'location': {'latLng': {'latitude': origin['lat'], 'longitude': origin['lng']}}},
        'destination': {'location': {'latLng': {'latitude': destination['lat'], 'longitude': destination['lng']}}},
        'travelMode': 'DRIVE',
        'routingPreference': 'TRAFFIC_AWARE',
        'extraComputations': ['TRAFFIC_ON_POLYLINE'],
        'polylineQuality': 'HIGH_QUALITY',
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
        data=json.dumps(payload).encode('utf-8'),
        headers=headers,
        method='POST',
    )
    try:
        with urllib.request.urlopen(req, timeout=8.0) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            routes = data.get('routes') or []
            if not routes:
                return None, 'No route returned by Google Routes API for this corridor.'
            return routes[0], None
    except urllib.error.HTTPError as exc:
        try:
            err_body = exc.read().decode('utf-8', errors='ignore')[:220]
        except Exception:
            err_body = str(exc)
        return None, f'Google Routes API HTTP {exc.code}: {err_body}'
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        return None, f'Unable to reach Google Routes API: {exc}'


def fetch_road_traffic(
    road_id: str | None = None,
    origin: dict | None = None,
    destination: dict | None = None,
    force_refresh: bool = False,
) -> dict:
    """Fetch traffic for one named Nagpur road, custom Nagpur coords, or all 6 roads."""
    api_key = get_api_key()
    now_ts = time.time()
    now_iso = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    if not api_key:
        return {
            'available': False,
            'city': 'Nagpur',
            'source': 'Google Routes API',
            'fetched_at': None,
            'cached': False,
            'message': 'GOOGLE_MAPS_API_KEY is not configured in .env. Add your key to enable real-time traffic.',
            'limitation': 'Google Routes API provides traffic for requested routes only, not every road in Nagpur.',
            'available_roads': [{'id': r['id'], 'name': r['name'], 'corridor_label': r['corridor_label']} for r in NAGPUR_ROADS],
            'routes': [],
        }

    # Custom Nagpur coordinates
    if origin and destination:
        try:
            o_lat, o_lng = float(origin['lat']), float(origin['lng'])
            d_lat, d_lng = float(destination['lat']), float(destination['lng'])
        except (KeyError, TypeError, ValueError):
            return {'available': False, 'message': 'Invalid origin/destination coordinates.', 'routes': []}
        if not (_in_nagpur_bounds(o_lat, o_lng) and _in_nagpur_bounds(d_lat, d_lng)):
            return {'available': False, 'message': 'Coordinates must be within Nagpur, Maharashtra.', 'routes': []}
        target_roads = [
            {
                'id': 'custom_route',
                'name': 'Selected Nagpur Route',
                'corridor_label': f'({o_lat:.4f},{o_lng:.4f}) → ({d_lat:.4f},{d_lng:.4f})',
                'origin': {'lat': o_lat, 'lng': o_lng},
                'destination': {'lat': d_lat, 'lng': d_lng},
            }
        ]
    elif road_id and road_id != 'all':
        road = NAGPUR_ROAD_MAP.get(road_id)
        if not road:
            return {'available': False, 'message': f'Unknown Nagpur road id: {road_id}', 'routes': []}
        target_roads = [road]
    else:
        target_roads = NAGPUR_ROADS

    routes_out = []
    errors = []
    any_cached = False

    for road in target_roads:
        cache_key = f"{road['id']}:{road['origin']['lat']},{road['origin']['lng']}:{road['destination']['lat']},{road['destination']['lng']}"
        cached_entry = _ROUTE_CACHE.get(cache_key)
        if cached_entry:
            age = now_ts - cached_entry['ts']
            if (not force_refresh and age < CACHE_TTL_SECONDS) or (force_refresh and age < REFRESH_COOLDOWN_SECONDS):
                data_copy = dict(cached_entry['data'])
                data_copy['cached'] = True
                routes_out.append(data_copy)
                any_cached = True
                continue

        raw_route, err = _call_google_routes_api(road['origin'], road['destination'], api_key)
        if err or not raw_route:
            errors.append(f"{road['name']}: {err or 'Unavailable'}")
            routes_out.append(
                {
                    'id': road['id'],
                    'name': road['name'],
                    'corridor_label': road.get('corridor_label', road['name']),
                    'available': False,
                    'traffic_available': False,
                    'status': 'Unavailable',
                    'color': '#94A3B8',
                    'message': err or 'Traffic data unavailable for this road.',
                    'source': 'Google Routes API',
                    'fetched_at': now_iso,
                    'cached': False,
                    'coords': [],
                    'segments': [],
                }
            )
            continue

        processed = process_route_response(road, raw_route, now_iso)
        _ROUTE_CACHE[cache_key] = {'ts': now_ts, 'data': processed}
        routes_out.append(processed)

    ok_count = sum(1 for r in routes_out if r.get('available'))
    msg = (
        f'Loaded Google Routes API data for {ok_count}/{len(target_roads)} Nagpur road(s).'
        if ok_count
        else ('Traffic data unavailable. ' + '; '.join(errors[:2]))
    )
    return {
        'available': ok_count > 0,
        'city': 'Nagpur',
        'source': 'Google Routes API',
        'fetched_at': now_iso,
        'cached': any_cached,
        'message': msg,
        'errors': errors,
        'limitation': 'Google Routes API provides traffic for requested routes only, not every road in Nagpur.',
        'available_roads': [{'id': r['id'], 'name': r['name'], 'corridor_label': r['corridor_label']} for r in NAGPUR_ROADS],
        'routes': routes_out,
    }
