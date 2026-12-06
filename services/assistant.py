"""Modular city intelligence assistant service for UrbanPulse AI (Nagpur).

Reads current Nagpur metrics from services.nagpur_data (data/nagpur_metrics.csv).
"""

from datetime import datetime

from services.nagpur_data import get_dashboard_metrics


def generate_city_insight(question: str) -> dict:
    """Return structured Nagpur city insights matching the active CSV dataset."""
    prompt = (question or '').strip()
    lowered = prompt.lower()
    dash = get_dashboard_metrics()

    if not dash.get('available'):
        return {
            'reply': 'Data Currently Unavailable for Nagpur.',
            'city': 'Nagpur',
            'source': 'nagpur_metrics.csv',
            'timestamp': datetime.now().strftime('%I:%M %p'),
        }

    traffic_val = dash['traffic']['value']
    aqi_val = dash['aqi']['value']
    aqi_status = dash['aqi']['status']
    waste_val = dash['waste']['value']
    water_val = dash['water']['value']
    data_date = dash['date']

    if not prompt:
        reply = (
            "Ask me about Nagpur's traffic index, air quality (AQI), "
            "waste collection, or water consumption."
        )
    elif any(k in lowered for k in ('traffic', 'road', 'jam', 'congestion', 'commute')):
        reply = (
            f"Nagpur Traffic Congestion Index on {data_date} is {traffic_val}% "
            f"({dash['traffic']['delta_text']})."
        )
    elif any(k in lowered for k in ('air', 'aqi', 'pollution', 'pm2.5', 'quality', 'weather')):
        reply = (
            f"Nagpur Air Quality (AQI) on {data_date} is {aqi_val} ({aqi_status})."
        )
    elif any(k in lowered for k in ('waste', 'garbage', 'trash', 'collection', 'clean')):
        reply = (
            f"Nagpur Waste Collected on {data_date} is {waste_val} tonnes/day."
        )
    elif any(k in lowered for k in ('water', 'supply', 'reservoir', 'usage', 'consumption')):
        reply = (
            f"Nagpur Water Consumption on {data_date} is {water_val} ML/day."
        )
    else:
        reply = (
            f"Nagpur Summary ({data_date}) — Traffic Index: {traffic_val}%, "
            f"AQI: {aqi_val} ({aqi_status}), Waste Collected: {waste_val} tonnes/day, "
            f"Water Consumption: {water_val} ML/day."
        )

    return {
        'reply': reply,
        'city': 'Nagpur',
        'source': dash['source'],
        'timestamp': datetime.now().strftime('%I:%M %p'),
    }
