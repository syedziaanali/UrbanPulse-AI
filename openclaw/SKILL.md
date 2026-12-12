---
name: urbanpulse-nagpur
description: Query UrbanPulse AI Nagpur smart city metrics, RAG knowledge base, ML forecasts, Google Routes traffic corridors, and citizen complaint summaries via the Flask OpenClaw bridge API.
---

# UrbanPulse AI — OpenClaw Skill (Nagpur)

Use this skill to interact with a running UrbanPulse AI Flask server (`http://127.0.0.1:5000`).

## Authentication
Send either an authenticated Flask session cookie **or** the header:
```http
X-OpenClaw-Token: <OPENCLAW_API_TOKEN>
```
Configure `OPENCLAW_API_TOKEN` inside `.env` (never hardcode tokens).

## List Available Actions
```http
GET /api/openclaw/tools
```

## Execute an Action
```http
POST /api/openclaw/execute
Content-Type: application/json

{
  "action": "query_rag",
  "params": {
    "query": "What is the CPCB AQI classification?",
    "top_k": 3
  }
}
```

Supported actions: `get_city_metrics`, `query_rag`, `run_prediction`, `get_traffic_routes`, `get_complaints_summary`.
