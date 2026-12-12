"""Practical Retrieval-Augmented Generation (RAG) service for UrbanPulse AI (Nagpur).

Uses scikit-learn TF-IDF vectorization + cosine similarity to index and retrieve
relevant Nagpur documents, live database aggregates (complaints & ML forecasts),
and historical CSV metric summaries with source citations.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from services.nagpur_data import get_dashboard_metrics, load_nagpur_metrics_csv
from services.prediction import get_recent_predictions

BASE_DIR = Path(__file__).resolve().parent.parent
KB_PATH = BASE_DIR / 'data' / 'nagpur_knowledge_base.md'


def _chunk_markdown(text: str, source_name: str) -> list[dict]:
    """Split a markdown document into heading-aware semantic chunks."""
    chunks: list[dict] = []
    current_heading = 'Overview'
    buffer: list[str] = []

    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith('#'):
            if buffer:
                content = '\n'.join(buffer).strip()
                if content:
                    chunks.append(
                        {
                            'id': f'{source_name}#{len(chunks) + 1}',
                            'title': current_heading,
                            'content': content,
                            'source': source_name,
                            'data_type': 'knowledge_base',
                        }
                    )
                buffer = []
            current_heading = stripped.lstrip('#').strip() or 'Section'
        elif stripped:
            buffer.append(stripped)

    if buffer:
        content = '\n'.join(buffer).strip()
        if content:
            chunks.append(
                {
                    'id': f'{source_name}#{len(chunks) + 1}',
                    'title': current_heading,
                    'content': content,
                    'source': source_name,
                    'data_type': 'knowledge_base',
                }
            )
    return chunks


def _build_dynamic_documents(db_path: Path | None) -> list[dict]:
    """Create live-grounded text chunks from Nagpur CSV metrics, DB predictions & complaints."""
    docs: list[dict] = []

    # 1. Latest Nagpur dashboard metrics snapshot
    dash = get_dashboard_metrics()
    if dash.get('available'):
        docs.append(
            {
                'id': 'nagpur_metrics_latest',
                'title': f"Latest Nagpur Metrics ({dash['date']})",
                'content': (
                    f"As of {dash['date']}, Nagpur city metrics are: "
                    f"Traffic Congestion Index {dash['traffic']['value']}% ({dash['traffic']['delta_text']}), "
                    f"Air Quality AQI {dash['aqi']['value']} ({dash['aqi']['status']}), "
                    f"Waste Collection {dash['waste']['value']} tonnes/day, "
                    f"Water Consumption {dash['water']['value']} ML/day. "
                    f"Source: {dash['source']}."
                ),
                'source': 'data/nagpur_metrics_expanded.csv',
                'data_type': 'city_metrics',
            }
        )

    # 2. Historical summary per metric from CSV
    all_rows = load_nagpur_metrics_csv()
    by_metric: dict[str, list[float]] = {}
    for r in all_rows:
        by_metric.setdefault(r['metric'], []).append(float(r['value']))
    if by_metric:
        summary_lines = []
        for metric_name, vals in by_metric.items():
            summary_lines.append(
                f"{metric_name}: count={len(vals)}, min={min(vals):.1f}, max={max(vals):.1f}, "
                f"avg={sum(vals)/len(vals):.1f}"
            )
        docs.append(
            {
                'id': 'nagpur_metrics_summary',
                'title': 'Nagpur Historical Dataset Summary',
                'content': (
                    'Statistical summary across the Nagpur historical CSV dataset: '
                    + '; '.join(summary_lines)
                    + '.'
                ),
                'source': 'data/nagpur_metrics_expanded.csv',
                'data_type': 'historical_summary',
            }
        )

    # 3. Aggregated citizen complaints (no private user details)
    if db_path and db_path.exists():
        conn = sqlite3.connect(str(db_path))
        try:
            rows = conn.execute(
                'SELECT category, status, COUNT(*) FROM complaints GROUP BY category, status'
            ).fetchall()
            if rows:
                lines = [f'{cat} ({st}): {cnt}' for cat, st, cnt in rows]
                total = sum(r[2] for r in rows)
                docs.append(
                    {
                        'id': 'complaints_aggregate',
                        'title': 'Nagpur Citizen Complaints Summary',
                        'content': (
                            f'Total registered citizen complaints in Nagpur: {total}. '
                            'Breakdown by category and status: ' + ', '.join(lines) + '.'
                        ),
                        'source': 'urbanpulse.db:complaints',
                        'data_type': 'database_live',
                    }
                )
        except sqlite3.Error:
            pass
        finally:
            conn.close()

        # 4. Recent ML prediction outputs
        try:
            preds = get_recent_predictions(db_path, limit=4)
            for idx, p in enumerate(preds, start=1):
                docs.append(
                    {
                        'id': f'prediction_{idx}',
                        'title': f"Latest {p['category']} Forecast ({p['location']})",
                        'content': (
                            f"ML Forecast (PREDICTED, not actual) for {p['category']} in {p['location']}: "
                            f"next value {p['next_day_value']} ({p['next_day_date']}) using {p['model_name']}. "
                            f"Evaluation MAE={p.get('mae')}, RMSE={p.get('rmse')}, R2={p.get('r2_score')}. "
                            f"Insight: {p.get('insight_text') or ''}"
                        ),
                        'source': 'urbanpulse.db:prediction_records',
                        'data_type': 'ml_prediction',
                    }
                )
        except sqlite3.Error:
            pass

    return docs


def build_rag_corpus(db_path: Path | None = None) -> list[dict]:
    """Assemble full RAG document corpus from markdown knowledge base + live Nagpur data."""
    docs: list[dict] = []
    if KB_PATH.exists():
        docs.extend(_chunk_markdown(KB_PATH.read_text(encoding='utf-8'), 'data/nagpur_knowledge_base.md'))
    docs.extend(_build_dynamic_documents(db_path))
    return docs


def retrieve_context(
    query: str,
    db_path: Path | None = None,
    top_k: int = 3,
    min_score: float = 0.03,
) -> dict:
    """Retrieve top-k Nagpur documents using TF-IDF cosine similarity."""
    cleaned_query = (query or '').strip()
    docs = build_rag_corpus(db_path)

    if not docs:
        return {
            'query': cleaned_query,
            'method': 'TF-IDF + Cosine Similarity',
            'indexed_chunks': 0,
            'results': [],
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        }

    if not cleaned_query:
        return {
            'query': '',
            'method': 'TF-IDF + Cosine Similarity',
            'indexed_chunks': len(docs),
            'results': [],
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        }

    corpus_texts = [f"{d['title']}. {d['content']}" for d in docs]
    vectorizer = TfidfVectorizer(stop_words='english', ngram_range=(1, 2))
    doc_matrix = vectorizer.fit_transform(corpus_texts)
    query_vec = vectorizer.transform([cleaned_query])
    scores = cosine_similarity(query_vec, doc_matrix).flatten()

    ranked_indices = np.argsort(scores)[::-1][: max(1, min(top_k, len(docs)))]
    results = []
    for idx in ranked_indices:
        score = float(scores[idx])
        if score < min_score:
            continue
        doc = docs[int(idx)]
        results.append(
            {
                'id': doc['id'],
                'title': doc['title'],
                'content': doc['content'],
                'source': doc['source'],
                'data_type': doc['data_type'],
                'similarity_score': round(score, 4),
            }
        )

    return {
        'query': cleaned_query,
        'method': 'TF-IDF + Cosine Similarity (scikit-learn)',
        'indexed_chunks': len(docs),
        'results': results,
        'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    }


def get_rag_status(db_path: Path | None = None) -> dict:
    """Return indexing metadata for RAG health checks and diagnostics."""
    docs = build_rag_corpus(db_path)
    sources = sorted({d['source'] for d in docs})
    return {
        'available': len(docs) > 0,
        'method': 'TF-IDF + Cosine Similarity (scikit-learn)',
        'indexed_chunks': len(docs),
        'sources': sources,
        'city_scope': 'Nagpur, Maharashtra, India',
        'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    }


def answer_with_rag(question: str, db_path: Path | None = None, top_k: int = 3) -> dict:
    """Generate a grounded Nagpur answer backed strictly by retrieved RAG chunks."""
    retrieval = retrieve_context(question, db_path=db_path, top_k=top_k)
    matches = retrieval['results']
    if not matches:
        return {
            'query': retrieval['query'],
            'answer': (
                'No matching Nagpur records or knowledge base passages were retrieved for this query. '
                'Try asking about AQI, traffic corridors, waste collection, water consumption, ML forecasts, or complaints.'
            ),
            'citations': [],
            'retrieved_chunks': [],
            'method': retrieval['method'],
            'indexed_chunks': retrieval['indexed_chunks'],
            'timestamp': retrieval['timestamp'],
        }

    top_snippets = [f"[{m['title']}] {m['content']}" for m in matches[:2]]
    citations = [
        {
            'source': m['source'],
            'title': m['title'],
            'similarity_score': m['similarity_score'],
            'data_type': m['data_type'],
        }
        for m in matches
    ]
    return {
        'query': retrieval['query'],
        'answer': ' '.join(top_snippets),
        'citations': citations,
        'retrieved_chunks': matches,
        'method': retrieval['method'],
        'indexed_chunks': retrieval['indexed_chunks'],
        'timestamp': retrieval['timestamp'],
    }
