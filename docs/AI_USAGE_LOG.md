# AI Usage Log — UrbanPulse AI

This log honestly documents how AI coding assistance was used during the development of **UrbanPulse AI (Nagpur Smart City Intelligence Platform)** for JD CAP Winter School 2026 Activity 1. No entries are fabricated.

| Date | Area / File(s) | AI Assistance Used | Human Verification / Outcome |
| --- | --- | --- | --- |
| 2026-12-05 | Landing page (`src/components/`, `src/pages/`, `src/assets/`) | Assisted with building the React + Vite + Tailwind landing page and generating Nagpur city visual assets (`hero-city.jpg`, `vision-city.jpg`). | Built successfully with `npm run build`; served via Flask at `/`. |
| 2026-12-05 to 2026-12-06 | Auth, Dashboard, City Map, Analytics (`app.py`, `templates/`, `static/`, `services/nagpur_data.py`) | Assisted with Flask session auth, SQLite schema, Leaflet + OpenStreetMap integration, Chart.js graphs, and CSV ingestion. | Committed as `c0a59f7` and pushed to `https://github.com/syedziaanali/UrbanPulse-AI.git`. |
| 2026-12-12 | Remaining 5 modules (`prediction_center`, `ai_assistant`, `complaints`, `reports`, `settings`, `services/modules_db.py`, `services/reports.py`) | Assisted with implementing all 8 modules, ReportLab PDF export (lazy import fix after `ModuleNotFoundError`), and RBAC complaint handling. | Verified end-to-end with automated test scripts. |
| 2026-12-12 | 365-day dataset integration (`data/nagpur_metrics_expanded.csv`) | Switched data loader (`services/nagpur_data.py`) to the user-supplied 1,460-row Nagpur synthetic dataset and removed `(DEMO_ONLY)` display suffixes. | Confirmed 0 `(DEMO_ONLY)` occurrences across all rendered routes/APIs. |
| 2026-12-12 | Multi-parameter ML engine (`services/traffic_prediction.py`, `air_quality_prediction.py`, `waste_prediction.py`, `water_prediction.py`, `prediction_utils.py`) | Designed separate chronological holdout scikit-learn models (`RandomForestRegressor`, `GradientBoostingRegressor`, `Ridge`, `ExtraTreesRegressor`) with honest ward/meter refusal guards. | Verified MAE, RMSE, R², and classification accuracy on chronological holdout split. |
| 2026-12-12 | Google Routes API traffic service (`services/google_traffic_service.py`, `static/js/dashboard.js`) | Implemented polyline decoding, `speedReadingIntervals` coloring (`NORMAL`/`SLOW`/`TRAFFIC_JAM`), caching, and Leaflet rendering without fake road overlays. | Polyline/interval unit checks passed; live API test caught `403 PERMISSION_DENIED` pending Google Cloud billing/Routes API enablement. |
| 2026-12-12 | Theme update (`static/css/dashboard.css`, `static/css/modules.css`, `templates/_sidebar.html`) | Updated theme to soft light-blue gradient, glass-style white cards, and deep navy-blue sidebar across all 8 modules. | Committed as `ccca9a2` and pushed to GitHub. |
| 2026-12-12 | JD CAP requirements (`services/rag_service.py`, `mcp_server/`, `openclaw/`, `tests/test_urbanpulse.py`, `README.md`, `docs/`) | Implemented TF-IDF cosine RAG service, stdio MCP JSON-RPC 2.0 server, OpenClaw skill bridge API, 16-test `pytest` suite, and technical documentation. | Verified by running `pytest -v` (results recorded in `docs/REQUIREMENT_AUDIT_REPORT.md`). |

## Key Limitations & Honesty Notes
- The bundled `data/nagpur_metrics_expanded.csv` is synthetic sample data (`is_real_data = False`) and is not represented as verified live municipal telemetry.
- Google Routes API returns traffic only for explicitly requested corridors and requires a billing-enabled Google Cloud project with `Routes API` enabled.
- GitHub commit history reflects actual commits made during development without fabricated backdated commits.
