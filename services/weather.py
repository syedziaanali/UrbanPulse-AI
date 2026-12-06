"""Air Quality and Weather service for UrbanPulse AI (Nagpur).

Reuses services.nagpur_data for data.gov.in CPCB AQI fetching + SQLite history,
and optionally fetches temperature/condition from OpenWeatherMap if configured.
"""

import json
import os
import urllib.error
import urllib.parse
import urllib.request

from services.nagpur_data import fetch_and_store_nagpur_aqi

DEFAULT_LAT = '21.1458'
DEFAULT_LON = '79.0882'


def _fetch_json(url: str, timeout: float = 4.0) -> dict | None:
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'UrbanPulseAI/1.0'})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode('utf-8'))
    except (urllib.error.URLError, TimeoutError, ValueError):
        return None


def get_nagpur_weather_and_aqi() -> dict:
    """Return Nagpur AQI from data.gov.in (and optional OpenWeatherMap temperature)."""
    aqi_res = fetch_and_store_nagpur_aqi()
    owm_key = (os.environ.get('OPENWEATHER_API_KEY') or '').strip()
    lat = os.environ.get('NAGPUR_LAT', DEFAULT_LAT)
    lon = os.environ.get('NAGPUR_LON', DEFAULT_LON)

    stations = aqi_res.get('stations') or []
    first_station = stations[0] if stations else {}

    result = {
        'city': 'Nagpur',
        'source': 'data.gov.in' if aqi_res.get('available') else 'fallback',
        'station': first_station.get('station'),
        'last_update': aqi_res.get('last_updated'),
        'aqi': aqi_res.get('aqi', 78),
        'aqi_status': aqi_res.get('aqi_status', 'Good Air Quality'),
        'pollutants': first_station.get('pollutants', {}),
        'temp_c': None,
        'condition': None,
    }

    if owm_key and owm_key != 'your_openweathermap_api_key_here':
        weather_url = (
            'https://api.openweathermap.org/data/2.5/weather?'
            + urllib.parse.urlencode(
                {'lat': lat, 'lon': lon, 'appid': owm_key, 'units': 'metric'}
            )
        )
        weather_data = _fetch_json(weather_url)
        if weather_data and 'main' in weather_data:
            result['temp_c'] = round(weather_data['main'].get('temp', 0))
            weather_list = weather_data.get('weather') or []
            if weather_list:
                result['condition'] = weather_list[0].get('main')
            if result['source'] == 'fallback':
                result['source'] = 'openweathermap'

    return result
