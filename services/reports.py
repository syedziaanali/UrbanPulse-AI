"""Report generation & export service (JSON, CSV, PDF) for UrbanPulse AI (Nagpur)."""

import csv
import io
import sqlite3
from datetime import datetime
from pathlib import Path

from services.nagpur_data import get_analytics_data
from services.prediction import get_recent_predictions

REPORT_TITLES = {
    'traffic': 'Traffic Flow & Congestion Report — Nagpur',
    'air_quality': 'Air Quality (AQI) Report — Nagpur',
    'waste': 'Waste Management Report — Nagpur',
    'water': 'Water Usage Report — Nagpur',
    'complaints': 'Citizen Complaints Report — Nagpur',
    'overall': 'Overall City Performance Report — Nagpur',
}


def build_report_data(
    category: str,
    range_key: str,
    start_date: str | None,
    end_date: str | None,
    db_path: Path,
) -> dict:
    """Compile a structured Nagpur report using only available database and CSV records."""
    effective_range = '30d' if range_key == 'monthly' else range_key
    analytics = get_analytics_data(effective_range, start_date, end_date, db_path)

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    complaint_rows = conn.execute(
        """
        SELECT complaint_code, title, category, location, status, incident_datetime, created_at
        FROM complaints
        ORDER BY id DESC
        """
    ).fetchall()
    conn.close()

    complaints = [dict(r) for r in complaint_rows]
    preds = get_recent_predictions(db_path, limit=4)
    generated_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    sections = []
    sources = set()

    def _add_metric_section(key: str, label: str, unit: str):
        block = analytics.get(key, {})
        if not block.get('available'):
            sections.append(
                {
                    'title': label,
                    'available': False,
                    'data_classification': 'Unavailable',
                    'summary': 'Data Currently Unavailable',
                    'rows': [],
                    'labels': [],
                    'values': [],
                }
            )
            return
        vals = block.get('aqi') if key == 'air_quality' else block.get('values', [])
        labels = block.get('labels', [])
        avg_val = round(sum(vals) / len(vals), 2) if vals else 0
        min_val = round(min(vals), 2) if vals else 0
        max_val = round(max(vals), 2) if vals else 0
        sources.add(block.get('source', 'Nagpur Dataset'))
        sections.append(
            {
                'title': label,
                'available': True,
                'data_classification': 'Historical Dataset',
                'latest': block.get('value'),
                'status': block.get('status'),
                'avg': f'{avg_val} {unit}',
                'min': f'{min_val} {unit}',
                'max': f'{max_val} {unit}',
                'labels': labels,
                'values': vals,
                'rows': [{'date': d, 'metric': label, 'value': v, 'unit': unit} for d, v in zip(labels, vals)],
                'source': block.get('source'),
                'last_updated': block.get('last_updated'),
            }
        )

    if category in ('traffic', 'overall'):
        _add_metric_section('traffic', 'Traffic Congestion Index', '%')
    if category in ('air_quality', 'overall'):
        _add_metric_section('air_quality', 'Air Quality (AQI)', 'AQI')
    if category in ('waste', 'overall'):
        _add_metric_section('waste', 'Waste Collection', 'tonnes/day')
    if category in ('water', 'overall'):
        _add_metric_section('water', 'Water Consumption', 'ML/day')

    if category in ('complaints', 'overall'):
        if complaints:
            sources.add('UrbanPulse AI Complaints Database (Nagpur)')
            sections.append(
                {
                    'title': 'Registered Citizen Complaints',
                    'available': True,
                    'data_classification': 'Live Database Records',
                    'latest': f'{len(complaints)} total',
                    'status': f"{sum(1 for c in complaints if c['status'] == 'Resolved')} resolved",
                    'rows': [
                        {
                            'date': c['created_at'][:10],
                            'metric': f"{c['complaint_code']} — {c['category']}",
                            'value': c['status'],
                            'unit': c['location'],
                        }
                        for c in complaints
                    ],
                    'labels': [],
                    'values': [],
                }
            )
        else:
            sections.append(
                {
                    'title': 'Registered Citizen Complaints',
                    'available': False,
                    'data_classification': 'Unavailable',
                    'summary': 'No citizen complaints registered yet.',
                    'rows': [],
                    'labels': [],
                    'values': [],
                }
            )

    return {
        'title': REPORT_TITLES.get(category, 'UrbanPulse AI Report — Nagpur'),
        'category': category,
        'city': 'Nagpur, Maharashtra, India',
        'range_key': range_key,
        'start_date': analytics.get('start_bound'),
        'end_date': analytics.get('end_bound'),
        'generated_at': generated_at,
        'sources': sorted(sources) if sources else ['No verified sources available for selection'],
        'sections': sections,
        'predictions_summary': [
            {
                'category': p['category'],
                'location': p['location'],
                'next_day_date': p['next_day_date'],
                'next_day_value': p['next_day_value'],
                'model': p['model_name'],
            }
            for p in preds
        ],
    }


def export_report_csv(report: dict) -> str:
    """Serialize report rows to CSV string."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(['Report Title', report['title']])
    writer.writerow(['City', report['city']])
    writer.writerow(['Date Range', f"{report['start_date']} to {report['end_date']}"])
    writer.writerow(['Generated At', report['generated_at']])
    writer.writerow(['Sources', '; '.join(report['sources'])])
    writer.writerow([])
    writer.writerow(['Section', 'Date', 'Metric', 'Value', 'Unit / Location'])

    for sec in report['sections']:
        if not sec['available']:
            writer.writerow([sec['title'], '', 'Data Currently Unavailable', '', ''])
        else:
            for r in sec['rows']:
                writer.writerow([sec['title'], r['date'], r['metric'], r['value'], r['unit']])
    return buf.getvalue()


def export_report_pdf(report: dict) -> bytes:
    """Render a clean branded PDF report using ReportLab."""
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import inch
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            'reportlab is not installed in the active Python environment. '
            'Run: pip install reportlab'
        ) from exc

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'UPTitle',
        parent=styles['Heading1'],
        fontSize=18,
        textColor=colors.HexColor('#14213D'),
        spaceAfter=4,
    )
    brand_style = ParagraphStyle(
        'UPBrand',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#2563EB'),
        spaceAfter=6,
    )
    meta_style = ParagraphStyle(
        'UPMeta',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.HexColor('#475569'),
        spaceAfter=12,
    )
    sec_style = ParagraphStyle(
        'UPSec',
        parent=styles['Heading2'],
        fontSize=12.5,
        textColor=colors.HexColor('#14213D'),
        spaceBefore=12,
        spaceAfter=6,
    )

    story = [
        Paragraph('<b>UrbanPulse AI</b> • Smart City Intelligence (Nagpur)', brand_style),
        Paragraph(report['title'], title_style),
        Paragraph(
            f"Date Range: {report['start_date']} to {report['end_date']} | "
            f"Generated: {report['generated_at']}<br/>"
            f"Sources: {', '.join(report['sources'])}",
            meta_style,
        ),
    ]

    for sec in report['sections']:
        story.append(Paragraph(f"{sec['title']} ({sec['data_classification']})", sec_style))
        if not sec['available']:
            story.append(Paragraph('Data Currently Unavailable.', styles['Normal']))
            continue

        summary_line = f"Latest: {sec.get('latest', 'N/A')} | Status: {sec.get('status', 'N/A')}"
        if sec.get('avg'):
            summary_line += f" | Avg: {sec['avg']} | Min: {sec['min']} | Max: {sec['max']}"
        story.append(Paragraph(summary_line, meta_style))

        table_data = [['Date', 'Metric', 'Value', 'Unit / Location']]
        for r in sec['rows'][:20]:
            table_data.append([str(r['date']), str(r['metric']), str(r['value']), str(r['unit'])])

        tbl = Table(table_data, colWidths=[1.1 * inch, 2.7 * inch, 1.3 * inch, 1.6 * inch])
        tbl.setStyle(
            TableStyle(
                [
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2563EB')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, -1), 8.5),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F4F7FC')]),
                    ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#DBE4F2')),
                    ('PADDING', (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(tbl)
        story.append(Spacer(1, 6))

    doc.build(story)
    return buf.getvalue()
