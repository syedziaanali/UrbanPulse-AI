# UrbanPulse AI — Technical Documentation

## 1. System Architecture

```mermaid
flowchart LR
    UI["React Landing + Jinja2/JS Dashboard (8 Modules)"] --> Flask["Flask Backend (app.py)"]
    Flask --> DB[("SQLite (urbanpulse.db)")]
    Flask --> CSV["Nagpur CSV (data/nagpur_metrics_expanded.csv)"]
    Flask --> ML["ML Forecasting Engine (services/*_prediction.py)"]
    Flask --> RAG["RAG Service (services/rag_service.py)"]
    Flask --> Traffic["Google Routes Service (services/google_traffic_service.py)"]
    Flask --> Reports["Reports Export (CSV / ReportLab PDF)"]
    OpenClaw["OpenClaw Agent"] -->|X-OpenClaw-Token / Session| Flask
    MCPClient["MCP Client"] -->|stdio JSON-RPC 2.0| MCP["mcp_server/urbanpulse_mcp_server.py"]
    MCP --> ML
    MCP --> RAG
    MCP --> Traffic
```

## 2. Technology Stack
- **Frontend**: React 19, Vite, Tailwind CSS (landing page); HTML5, CSS3, Vanilla JS, Chart.js, Leaflet.js + OpenStreetMap (authenticated dashboard).
- **Backend**: Python 3.14, Flask, Werkzeug (password hashing & sessions).
- **Database**: SQLite (`urbanpulse.db`).
- **Machine Learning & RAG**: scikit-learn (`RandomForestRegressor`, `GradientBoostingRegressor`, `Ridge`, `ExtraTreesRegressor`, `TfidfVectorizer`, `cosine_similarity`), NumPy.
- **Reporting & Images**: ReportLab (lazy-loaded for PDF export), Pillow.
- **Testing**: pytest.

## 3. Database Schema (`urbanpulse.db`)
- `users` — Accounts with `id`, `name`, `email`, `role`, `password_hash`, `avatar_path`.
- `user_settings` — Notification preferences, date/time formats, default city (`Nagpur`).
- `complaints` — Citizen complaints (`NGP-YYYY-XXXX`), category, GPS coords, photo filename, status, resolution remarks.
- `complaint_status_history` — Audit trail of every status transition.
- `chat_history` — Persisted AI Assistant conversations per user.
- `actual_readings` — Dedicated table separating real/actual observations from forecasts.
- `prediction_records` — Persisted ML forecasts, horizon label, model version, `MAE`, `RMSE`, `R²`, accuracy, `data_quality`, and insight text.
- `generated_reports` — Report generation history.
- `notifications` — User notifications.
- `air_quality_history` & `traffic_history` — Optional live API reading history.

## 4. Key API Endpoints

| Endpoint | Method | Auth | Purpose |
| --- | --- | --- | --- |
| `/api/weather` | `GET` | Session | Nagpur weather & CPCB AQI sync |
| `/api/city-map` | `GET` | Session | Aggregated Nagpur geospatial layers |
| `/api/analytics` | `GET` | Session | Filtered time-series (`today`, `7d`, `30d`, `custom`) |
| `/api/traffic/routes` | `GET`, `POST` | Session | Google Routes API traffic-aware Nagpur segments |
| `/api/predictions/traffic` | `GET`, `POST` | Session | `RandomForestRegressor` 15–60 min forecast |
| `/api/predictions/air-quality` | `GET`, `POST` | Session | `GradientBoostingRegressor` 1–24 hr forecast |
| `/api/predictions/waste` | `GET`, `POST` | Session | `Ridge` 1–7 day forecast |
| `/api/predictions/water` | `GET`, `POST` | Session | `ExtraTreesRegressor` 1 hr–7 day forecast |
| `/api/predictions/history` | `GET` | Session | Saved forecast history |
| `/api/assistant` | `POST` | Session | RAG-grounded AI Assistant chat |
| `/api/complaints` | `GET`, `POST` | Session | List/submit Nagpur complaints |
| `/api/complaints/<id>` | `GET`, `PATCH` | Session / Admin | View details or update status (RBAC) |
| `/api/reports` | `GET` | Session | Structured report JSON |
| `/api/reports/export/csv` | `GET` | Session | Download report CSV |
| `/api/reports/export/pdf` | `GET` | Session | Download ReportLab PDF |
| `/api/rag/status` | `GET` | Session / Token | RAG index health & chunk counts |
| `/api/rag/query` | `POST` | Session / Token | TF-IDF cosine retrieval with citations |
| `/api/openclaw/tools` | `GET` | Session / Token | OpenClaw action manifest |
| `/api/openclaw/execute` | `POST` | Session / Token | Execute validated OpenClaw action |

## 5. Multi-Parameter ML Forecasting (v2.0)
All four forecasting services live in separate modules and share `services/prediction_utils.py`:
- Past-only features: `lag_1`, `lag_2`, `lag_7`, `roll_7`, `roll_30`, `is_weekend`, cyclical day-of-week (`sin`/`cos`), cyclical day-of-year (`sin`/`cos`), and trend index.
- Chronological 80/20 holdout evaluation (no shuffling, zero future-data leakage).
- Strict separation of `VERIFIED_REAL` vs `SYNTHETIC_DEMO` training records.
- Honest refusals when ward-level waste or meter-level water zone data is absent.

## 6. RAG, MCP, and OpenClaw Integrations
- **RAG (`services/rag_service.py`)**: Heading-aware chunking of `data/nagpur_knowledge_base.md` combined with live aggregated DB/CSV documents, indexed via `TfidfVectorizer(stop_words='english', ngram_range=(1, 2))` and ranked by cosine similarity.
- **MCP (`mcp_server/urbanpulse_mcp_server.py`)**: Implements stdio JSON-RPC 2.0 (`initialize`, `tools/list`, `tools/call`, `resources/list`, `resources/read`) with 6 tools and 2 resources.
- **OpenClaw (`openclaw/manifest.json`, `openclaw/SKILL.md`, `services/openclaw_bridge.py`)**: Exposes validated actions authenticated via Flask session or `X-OpenClaw-Token` (`OPENCLAW_API_TOKEN` in `.env`).

## 7. Security & Environment Variables
- Secrets stay exclusively in `.env` (git-ignored) and are loaded at startup by `load_env_file()` in `app.py`.
- `GOOGLE_MAPS_API_KEY`, `DATA_GOV_IN_API_KEY`, `OPENWEATHER_API_KEY`, `OPENAI_API_KEY`, and `OPENCLAW_API_TOKEN` are never rendered into HTML or frontend JavaScript.
- Passwords hashed with `werkzeug.security`.
- Admin complaint mutations enforce role-based access (`403` for non-admin users).

## 8. Deployment Notes
For executable local demonstration: `python app.py` (serves `dist/` landing page and all Flask modules at `http://127.0.0.1:5000/`).
For production WSGI hosting (e.g., Render/Railway), set all required environment variables and run `gunicorn app:app` (add `gunicorn` to your deployment config).
