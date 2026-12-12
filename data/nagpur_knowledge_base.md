# UrbanPulse AI — Nagpur Smart City Knowledge Base

## Overview
UrbanPulse AI is a Smart City Intelligence Platform exclusively focused on Nagpur, Maharashtra, India (coordinates: 21.1458° N, 79.0882° E). It integrates monitoring, analytics, machine learning forecasting, geospatial mapping, citizen complaints, reporting, RAG-grounded AI assistance, MCP tool access, and OpenClaw agent skill integration.

## Geographic Scope & Major Corridors
All analytics, predictions, traffic routes, and complaints are scoped to Nagpur, Maharashtra:
- **Wardha Road**: Ajni Square (21.1249, 79.0772) to Airport South (21.0815, 79.0558).
- **Central Avenue Road**: Variety Square (21.1458, 79.0824) to Agrasen Chowk / Gandhibagh (21.1516, 79.1157).
- **Hingna Road**: Ambazari T-Point (21.1292, 79.0439) to Hingna MIDC (21.1023, 78.9839).
- **Kamptee Road**: LIC Square (21.1563, 79.0848) to Automotive Square (21.1869, 79.1128).
- **Amravati Road**: Variety Square (21.1458, 79.0824) to Wadi (21.1539, 79.0056).
- **Nagpur Ring Road**: Chinchbhavan (21.1008, 79.0697) to Mankapur (21.1795, 79.0725).

## CPCB Air Quality Index (AQI) Classification
- **0–50**: Good Air Quality — Minimal impact.
- **51–100**: Satisfactory — Minor breathing discomfort to sensitive people.
- **101–200**: Moderate Air Quality — Breathing discomfort to people with lung/heart disease.
- **201–300**: Poor Air Quality — Breathing discomfort on prolonged exposure.
- **301–500**: Very Poor / Severe — Respiratory illness on prolonged exposure.

## Traffic Congestion Thresholds
- **Index < 45 (NORMAL)**: Smooth traffic flow, minimal delay (rendered Green `#22C55E`).
- **Index 45–69 (SLOW)**: Moderate congestion (rendered Orange `#F97316`).
- **Index >= 70 (TRAFFIC_JAM)**: Heavy congestion (rendered Red `#EF4444`).
Note: Google Routes API provides traffic for explicitly requested corridors only, not every road in Nagpur.

## Multi-Parameter ML Prediction Models (v2.0)
All models use past-only lag features (`lag_1`, `lag_2`, `lag_7`), rolling averages (`7d`, `30d`), and cyclical calendar encodings with chronological holdout validation (no future-data leakage):
- **Traffic Prediction**: `RandomForestRegressor` (15m, 30m, 45m, 60m short-term horizon).
- **Air Quality Prediction**: `GradientBoostingRegressor` (1h, 3h, 6h, 12h, 24h horizon).
- **Waste Management Prediction**: `Ridge Regression` (1d, 3d, 7d horizon; city-wide scope).
- **Water Usage Prediction**: `ExtraTreesRegressor` (1h, 6h, 12h, 24h, 7d horizon; city-wide scope).

## Data Sources & Transparency
- **Primary Time-Series Dataset**: `data/nagpur_metrics_expanded.csv` (365 daily records per metric, 1,460 rows total, covering 2025-12-07 to 2026-12-06). These records are synthetic sample data (`is_real_data = False`) intended for testing, visualization, and model experimentation.
- **Live Air Quality**: Optional CPCB real-time feed via `data.gov.in` (`DATA_GOV_IN_API_KEY`).
- **Live Traffic**: Optional Google Routes API (`GOOGLE_MAPS_API_KEY` kept server-side in `.env`).
- **Live Weather**: Optional OpenWeatherMap API (`OPENWEATHER_API_KEY`).
- Predictions trained on synthetic data are labeled explicitly as `SYNTHETIC_DEMO`. Ward-level waste forecasts and zone-level water meter forecasts are declined when underlying training records are absent.

## Citizen Complaints Workflow
Citizens can submit Nagpur civic issues across 8 categories: Traffic Issues, Garbage / Waste, Water Supply, Air Pollution, Road Damage, Street Lights, Drainage Issues, and Other. Every complaint receives a unique `NGP-YYYY-XXXX` tracking ID and follows statuses: Submitted, Under Review, Assigned, In Progress, Resolved, or Rejected. Only Civic Administrators can filter across all users and update complaint statuses.
