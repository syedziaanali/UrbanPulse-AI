# UrbanPulse AI — Smart City Intelligence Platform (Nagpur)

UrbanPulse AI is a full-stack Smart City Intelligence Platform built exclusively for **Nagpur, Maharashtra, India** (`21.1458° N, 79.0882° E`). It combines a React + Vite landing page, a Flask backend service layer, SQLite persistence, Leaflet/OpenStreetMap geospatial mapping, multi-parameter scikit-learn forecasting, a TF-IDF RAG knowledge engine, an MCP stdio server, and an OpenClaw agent skill integration.

## Modules (8 Working Modules)
1. **Dashboard** (`/dashboard`) — KPI cards, Chart.js sparklines, weekly city trends, Leaflet Nagpur traffic map (Google Routes API ready), key insights, and embedded AI assistant.
2. **City Map** (`/city-map`) — Interactive Nagpur map with toggleable Traffic, Air Quality, Waste, and Water layers.
3. **Analytics** (`/analytics`) — Historical trends and date-range filters (`Today`, `Last 7 Days`, `Last 30 Days`, `Custom`).
4. **Prediction Center** (`/prediction-center`) — Multi-parameter ML forecasting (Traffic, Air Quality, Waste, Water) with chronological holdout evaluation (`MAE`, `RMSE`, `R²`, classification accuracy) and 95% residual intervals.
5. **AI Assistant** (`/ai-assistant`) — Conversational city assistant backed by Nagpur's DB, RAG retrieval, and optional external LLM API (`OPENAI_API_KEY`).
6. **Complaints** (`/complaints`) — Citizen issue reporting (`NGP-YYYY-XXXX` IDs), photo upload, GPS/Leaflet location picker, status history, and role-based admin workflow.
7. **Reports** (`/reports`) — Smart city performance reports with JSON, CSV, ReportLab PDF export, and print view.
8. **Settings** (`/settings`) — Profile & avatar upload, password change, notification preferences, and application defaults.

## AI & Agent Integrations
- **RAG Engine** — `services/rag_service.py` + `data/nagpur_knowledge_base.md` (TF-IDF + cosine similarity over Nagpur docs, CSV summaries, complaints aggregates, and ML predictions; exposed at `GET /api/rag/status` and `POST /api/rag/query`).
- **MCP Server** — `mcp_server/urbanpulse_mcp_server.py` (stdio JSON-RPC 2.0 server exposing 6 Nagpur tools and 2 resources).
- **OpenClaw Skill** — `openclaw/SKILL.md`, `openclaw/manifest.json`, and `services/openclaw_bridge.py` (`GET /api/openclaw/tools`, `POST /api/openclaw/execute`).

## Quick Start
```bash
# 1. Install Python dependencies
pip install -r requirements.txt

# 2. Configure environment variables
cp .env.example .env

# 3. Build React landing page (optional if dist/ already exists)
npm install
npm run build

# 4. Run Flask application
python app.py
```
Open `http://127.0.0.1:5000/`.

Demo accounts seeded in SQLite:
- Standard user: `pratik@urbanpulse.ai` / `Nagpur@2026`
- Civic Administrator: `admin@urbanpulse.ai` / `Admin@2026`

## Running Automated Tests
```bash
pytest -v
```

## Documentation
- [Technical Documentation](docs/TECHNICAL_DOCUMENTATION.md)
- [AI Usage Log](docs/AI_USAGE_LOG.md)
- [JD CAP Requirement Audit Report](docs/REQUIREMENT_AUDIT_REPORT.md)
- [MCP Server Guide](mcp_server/README.md)
- [OpenClaw Skill Guide](openclaw/SKILL.md)

## Data Transparency
The bundled dataset (`data/nagpur_metrics_expanded.csv`, 1,460 rows across 365 days) contains synthetic sample data (`is_real_data = False`) for development, visualization, and model testing. Optional live integrations (`DATA_GOV_IN_API_KEY`, `GOOGLE_MAPS_API_KEY`, `OPENWEATHER_API_KEY`, `OPENAI_API_KEY`) are read strictly from `.env` and never exposed to browser JavaScript.

## Repository Structure
```text
├── app.py                     # Flask application & API routes
├── data/                      # Nagpur CSV datasets & RAG knowledge base
├── docs/                      # Technical docs, AI usage log, audit report
├── mcp_server/                # MCP stdio JSON-RPC 2.0 server
├── openclaw/                  # OpenClaw agent skill manifest & guide
├── services/                  # Modular data, ML, RAG, traffic, reports & bridge logic
├── src/                       # React + Vite landing page source
├── static/                    # Dashboard & module CSS/JS assets
├── templates/                 # Jinja2 HTML templates (8 modules + auth)
└── tests/                     # Automated pytest test suite
```
