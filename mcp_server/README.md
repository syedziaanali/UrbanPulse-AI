# UrbanPulse AI — MCP Server (Nagpur)

A standards-compliant **Model Context Protocol (MCP)** stdio JSON-RPC 2.0 server exposing UrbanPulse AI's Nagpur smart-city tools and resources to any MCP-compatible AI client.

## Run
```bash
python mcp_server/urbanpulse_mcp_server.py
```

## Available Tools
- `get_nagpur_dashboard_metrics` — Latest Nagpur Traffic, AQI, Waste, and Water KPIs.
- `get_nagpur_analytics` — Historical series (`today`, `7d`, `30d`).
- `predict_nagpur_parameter` — Run ML forecasting for `traffic`, `air_quality`, `waste`, or `water`.
- `query_nagpur_rag` — TF-IDF cosine RAG retrieval with source citations.
- `get_nagpur_traffic_routes` — Google Routes API traffic status for major Nagpur corridors.
- `get_nagpur_complaints_summary` — Aggregated citizen complaint counts (privacy-safe).

## Available Resources
- `urbanpulse://nagpur/metrics/latest`
- `urbanpulse://nagpur/knowledge-base`
