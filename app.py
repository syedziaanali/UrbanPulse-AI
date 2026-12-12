"""UrbanPulse AI Flask application integrating existing Home Page with Flask auth & Dashboard."""

import os
import sqlite3
import uuid
from datetime import datetime
from functools import wraps
from pathlib import Path

from flask import (
    Flask,
    Response,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from services.assistant import generate_city_insight
from services.modules_db import init_module_tables
from services.nagpur_data import (
    get_analytics_data,
    get_city_map_data,
    get_dashboard_metrics,
    init_history_tables,
)
from services.google_traffic_service import NAGPUR_ROADS, fetch_road_traffic
from services.live_traffic import get_google_maps_js_key, get_live_nagpur_traffic
from services.openclaw_bridge import execute_openclaw_action, get_openclaw_manifest
from services.prediction import generate_nagpur_prediction, get_recent_predictions
from services.rag_service import answer_with_rag, get_rag_status
from services.traffic_prediction import predict_traffic
from services.air_quality_prediction import predict_air_quality
from services.waste_prediction import predict_waste
from services.water_prediction import predict_water
from services.reports import build_report_data, export_report_csv, export_report_pdf
from services.weather import get_nagpur_weather_and_aqi

BASE_DIR = Path(__file__).resolve().parent
DIST_DIR = BASE_DIR / 'dist'
DB_PATH = BASE_DIR / 'urbanpulse.db'
UPLOAD_COMPLAINTS_DIR = BASE_DIR / 'static' / 'uploads' / 'complaints'
UPLOAD_AVATARS_DIR = BASE_DIR / 'static' / 'uploads' / 'avatars'
ALLOWED_IMAGE_EXTS = {'png', 'jpg', 'jpeg', 'webp'}


def load_env_file(env_path: Path) -> None:
    """Populate os.environ from a local .env file if present (without overriding existing env vars)."""
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding='utf-8').splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env_file(BASE_DIR / '.env')

app = Flask(
    __name__,
    template_folder=str(BASE_DIR / 'templates'),
    static_folder=str(BASE_DIR / 'static'),
    static_url_path='/static',
)
app.secret_key = os.environ.get(
    'FLASK_SECRET_KEY', 'urbanpulse-ai-nagpur-session-secret-2026'
)
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024


def _is_admin_user() -> bool:
    return 'admin' in (session.get('user_role') or '').lower()


def _save_uploaded_image(file_storage, target_dir: Path) -> str | None:
    if not file_storage or not file_storage.filename:
        return None
    safe = secure_filename(file_storage.filename)
    if '.' not in safe:
        return None
    ext = safe.rsplit('.', 1)[1].lower()
    if ext not in ALLOWED_IMAGE_EXTS:
        return None
    target_dir.mkdir(parents=True, exist_ok=True)
    filename = f'{uuid.uuid4().hex}.{ext}'
    file_storage.save(str(target_dir / filename))
    return filename


def _get_or_create_settings(user_id: int) -> dict:
    db = get_db()
    row = db.execute(
        'SELECT * FROM user_settings WHERE user_id = ?', (user_id,)
    ).fetchone()
    if row is None:
        db.execute('INSERT INTO user_settings (user_id) VALUES (?)', (user_id,))
        db.commit()
        row = db.execute(
            'SELECT * FROM user_settings WHERE user_id = ?', (user_id,)
        ).fetchone()
    return dict(row)


def get_db() -> sqlite3.Connection:
    """Return a per-request SQLite connection with row dictionary access."""
    if 'db' not in g:
        conn = sqlite3.connect(str(DB_PATH))
        conn.row_factory = sqlite3.Row
        g.db = conn
    return g.db


@app.teardown_appcontext
def close_db(_exc) -> None:
    """Close database connection at the end of each request."""
    db = g.pop('db', None)
    if db is not None:
        db.close()


def init_db() -> None:
    """Create the users table if needed and ensure a default demo operator exists."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            role TEXT NOT NULL DEFAULT 'Urban Planner',
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    existing_demo = conn.execute(
        'SELECT id FROM users WHERE email = ?', ('pratik@urbanpulse.ai',)
    ).fetchone()
    if existing_demo is None:
        conn.execute(
            'INSERT INTO users (name, email, role, password_hash) VALUES (?, ?, ?, ?)',
            (
                'Pratik Tiwari',
                'pratik@urbanpulse.ai',
                'Urban Planner',
                generate_password_hash('Nagpur@2026'),
            ),
        )
    conn.commit()
    conn.close()


def compute_initials(name: str) -> str:
    """Derive 1-2 uppercase initials from a full name."""
    parts = [p for p in (name or '').strip().split() if p]
    if not parts:
        return 'UP'
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def login_required(view_func):
    """Redirect unauthenticated visitors to /login before accessing protected views."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return view_func(*args, **kwargs)

    return wrapped


def current_session_user():
    """Return active session user metadata or None."""
    if 'user_id' not in session:
        return None
    full_name = session.get('user_name', 'User')
    return {
        'id': session['user_id'],
        'name': full_name,
        'first_name': full_name.split()[0] if full_name.split() else full_name,
        'email': session.get('user_email', ''),
        'role': session.get('user_role', 'Urban Planner'),
        'initials': compute_initials(full_name),
    }


# ---------------------------------------------------------------------------
# Existing Home Page & React Asset Serving
# ---------------------------------------------------------------------------
@app.route('/')
def home():
    """Serve the existing UrbanPulse AI Home Page without altering its design."""
    if (DIST_DIR / 'index.html').exists():
        return send_from_directory(str(DIST_DIR), 'index.html')
    return (
        'Home page build not found. Run "npm run build" to generate dist/index.html.',
        500,
    )


@app.route('/features/<path:_slug>')
def feature_module(_slug):
    """Serve the built React entry so existing feature module links continue working."""
    if (DIST_DIR / 'index.html').exists():
        return send_from_directory(str(DIST_DIR), 'index.html')
    return redirect(url_for('home'))


@app.route('/assets/<path:filename>')
def dist_assets(filename):
    """Serve Vite-compiled JS, CSS, and image assets from dist/assets."""
    return send_from_directory(str(DIST_DIR / 'assets'), filename)


# ---------------------------------------------------------------------------
# Flask Session Authentication (Login, Sign Up, Logout)
# ---------------------------------------------------------------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    """Authenticate an existing user and create a Flask session."""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))

    error = None
    email_val = ''

    if request.method == 'POST':
        email_val = (request.form.get('email') or '').strip().lower()
        password = request.form.get('password') or ''

        db = get_db()
        user_row = db.execute(
            'SELECT id, name, email, role, password_hash FROM users WHERE email = ?',
            (email_val,),
        ).fetchone()

        if user_row is None:
            error = 'No account found with that email. Please sign up first.'
        elif not check_password_hash(user_row['password_hash'], password):
            error = 'Incorrect password. Please try again.'
        else:
            session.clear()
            session['user_id'] = user_row['id']
            session['user_name'] = user_row['name']
            session['user_email'] = user_row['email']
            session['user_role'] = user_row['role']
            return redirect(url_for('dashboard'))

    return render_template('login.html', error=error, email=email_val)


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    """Register a new user account in SQLite, sign them in, and redirect to Dashboard."""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))

    error = None
    form_data = {'name': '', 'email': '', 'role': 'Urban Planner'}

    if request.method == 'POST':
        name = (request.form.get('name') or '').strip()
        email = (request.form.get('email') or '').strip().lower()
        role = (request.form.get('role') or 'Urban Planner').strip()
        password = request.form.get('password') or ''
        confirm_password = request.form.get('confirm_password') or ''

        form_data = {'name': name, 'email': email, 'role': role}

        if len(name) < 2:
            error = 'Please enter your full name (at least 2 characters).'
        elif '@' not in email or '.' not in email:
            error = 'Please enter a valid work email address.'
        elif len(password) < 6:
            error = 'Password must be at least 6 characters long.'
        elif password != confirm_password:
            error = 'Passwords do not match.'
        else:
            db = get_db()
            existing = db.execute(
                'SELECT id FROM users WHERE email = ?', (email,)
            ).fetchone()
            if existing is not None:
                error = 'An account with this email already exists. Please login instead.'
            else:
                cur = db.execute(
                    'INSERT INTO users (name, email, role, password_hash) VALUES (?, ?, ?, ?)',
                    (name, email, role, generate_password_hash(password)),
                )
                db.commit()

                session.clear()
                session['user_id'] = cur.lastrowid
                session['user_name'] = name
                session['user_email'] = email
                session['user_role'] = role
                return redirect(url_for('dashboard'))

    return render_template('signup.html', error=error, form_data=form_data)


@app.route('/logout', methods=['GET', 'POST'])
def logout():
    """Destroy the active Flask session and return to the Home Page."""
    session.clear()
    return redirect(url_for('home'))


# ---------------------------------------------------------------------------
# Protected Dashboard & API Routes
# ---------------------------------------------------------------------------
@app.route('/dashboard')
@login_required
def dashboard():
    """Render the Nagpur Smart City Dashboard for authenticated users."""
    return render_template(
        'dashboard.html',
        user=current_session_user(),
        metrics=get_dashboard_metrics(),
        google_maps_js_key=get_google_maps_js_key(),
    )


@app.route('/api/traffic/live')
def api_traffic_live():
    """Return cached live Nagpur traffic from Google Routes API (never synthetic)."""
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401
    force = request.args.get('refresh') == '1'
    return jsonify(get_live_nagpur_traffic(force_refresh=force))


@app.route('/api/traffic/routes', methods=['GET', 'POST'])
def api_traffic_routes():
    """Fetch Google Routes API traffic_aware segments for Nagpur roads (key kept server-side)."""
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401
    if request.method == 'POST':
        payload = request.get_json(silent=True) or {}
        road_id = (payload.get('road_id') or payload.get('road') or 'all').strip()
        origin = payload.get('origin')
        destination = payload.get('destination')
        force = bool(payload.get('refresh', False))
    else:
        road_id = (request.args.get('road_id') or request.args.get('road') or 'all').strip()
        origin = None
        destination = None
        force = request.args.get('refresh') == '1'
    return jsonify(
        fetch_road_traffic(
            road_id=road_id,
            origin=origin,
            destination=destination,
            force_refresh=force,
        )
    )


@app.route('/city-map')
@login_required
def city_map():
    """Render the Nagpur City Map page for authenticated users."""
    return render_template('city_map.html', user=current_session_user())


@app.route('/analytics')
@login_required
def analytics():
    """Render the Nagpur Analytics page for authenticated users."""
    return render_template('analytics.html', user=current_session_user())


@app.route('/api/city-map')
def api_city_map():
    """Return real Nagpur geospatial layers (or Data Currently Unavailable)."""
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401

    return jsonify(get_city_map_data(DB_PATH))


@app.route('/api/analytics')
def api_analytics():
    """Return historical Nagpur analytics filtered by Today, 7d, 30d, or custom dates."""
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401

    range_key = (request.args.get('range') or '7d').strip()
    start_date = (request.args.get('start') or '').strip() or None
    end_date = (request.args.get('end') or '').strip() or None
    return jsonify(get_analytics_data(range_key, start_date, end_date, DB_PATH))


@app.route('/api/session')
def api_session():
    """Expose current authentication status to the Home Page navbar."""
    user = current_session_user()
    return jsonify({'authenticated': user is not None, 'user': user})


@app.route('/api/assistant', methods=['POST'])
def api_assistant():
    """Modular JSON endpoint powering both the Dashboard widget and full AI Assistant page."""
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401

    payload = request.get_json(silent=True) or {}
    question = (payload.get('question') or '').strip()
    result = generate_city_insight(question, DB_PATH)

    if question:
        now_ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        db = get_db()
        db.execute(
            'INSERT INTO chat_history (user_id, role, message, data_source, created_at) VALUES (?, ?, ?, ?, ?)',
            (session['user_id'], 'user', question, 'User Prompt', now_ts),
        )
        db.execute(
            'INSERT INTO chat_history (user_id, role, message, data_source, created_at) VALUES (?, ?, ?, ?, ?)',
            (session['user_id'], 'assistant', result['reply'], result.get('source', 'UrbanPulse AI'), now_ts),
        )
        db.commit()

    return jsonify(result)


@app.route('/api/chat/history')
def api_chat_history():
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401
    rows = get_db().execute(
        'SELECT role, message, data_source, created_at FROM chat_history WHERE user_id = ? ORDER BY id ASC LIMIT 60',
        (session['user_id'],),
    ).fetchall()
    return jsonify({'messages': [dict(r) for r in rows]})


@app.route('/api/chat/clear', methods=['POST'])
def api_chat_clear():
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401
    db = get_db()
    db.execute('DELETE FROM chat_history WHERE user_id = ?', (session['user_id'],))
    db.commit()
    return jsonify({'ok': True})


# ---------------------------------------------------------------------------
# New Module Pages & APIs: Prediction Center, AI Assistant, Complaints, Reports, Settings
# ---------------------------------------------------------------------------
@app.route('/prediction-center')
@login_required
def prediction_center():
    return render_template('prediction_center.html', user=current_session_user())


@app.route('/api/predictions/generate', methods=['POST'])
def api_predictions_generate():
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401
    payload = request.get_json(silent=True) or {}
    category = (payload.get('category') or 'traffic').strip()
    location = (payload.get('location') or 'Nagpur (City-wide)').strip()
    horizon_key = (payload.get('horizon_key') or '').strip() or None
    try:
        horizon_days = int(payload.get('horizon_days', 7))
    except (TypeError, ValueError):
        horizon_days = 7
    result = generate_nagpur_prediction(
        category, location, horizon_days, DB_PATH, session['user_id'], horizon_key=horizon_key
    )
    return jsonify(result)


def _handle_category_prediction(fn, default_horizon: str):
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401
    if request.method == 'POST':
        payload = request.get_json(silent=True) or {}
        location = (payload.get('location') or 'Nagpur (City-wide)').strip()
        horizon = (payload.get('horizon') or payload.get('horizon_key') or default_horizon).strip()
        save_db = DB_PATH
    else:
        location = (request.args.get('location') or 'Nagpur (City-wide)').strip()
        horizon = (request.args.get('horizon') or request.args.get('horizon_key') or default_horizon).strip()
        save_db = DB_PATH if request.args.get('save') == '1' else None
    result = fn(location=location, horizon_key=horizon, db_path=save_db, user_id=session['user_id'])
    return jsonify(result)


@app.route('/api/predictions/traffic', methods=['GET', 'POST'])
def api_predictions_traffic():
    return _handle_category_prediction(predict_traffic, '60m')


@app.route('/api/predictions/air-quality', methods=['GET', 'POST'])
def api_predictions_air_quality():
    return _handle_category_prediction(predict_air_quality, '24h')


@app.route('/api/predictions/waste', methods=['GET', 'POST'])
def api_predictions_waste():
    return _handle_category_prediction(predict_waste, '7d')


@app.route('/api/predictions/water', methods=['GET', 'POST'])
def api_predictions_water():
    return _handle_category_prediction(predict_water, '7d')


@app.route('/api/predictions/history')
def api_predictions_history():
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401
    return jsonify({'predictions': get_recent_predictions(DB_PATH, limit=10)})


@app.route('/ai-assistant')
@login_required
def ai_assistant_page():
    return render_template('ai_assistant.html', user=current_session_user())


@app.route('/complaints')
@login_required
def complaints_page():
    return render_template(
        'complaints.html',
        user=current_session_user(),
        is_admin=_is_admin_user(),
    )


@app.route('/api/complaints', methods=['GET', 'POST'])
def api_complaints():
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401

    db = get_db()
    if request.method == 'POST':
        title = (request.form.get('title') or '').strip()
        category = (request.form.get('category') or 'Other').strip()
        description = (request.form.get('description') or '').strip()
        location = (request.form.get('location') or '').strip()
        incident_dt = (request.form.get('incident_datetime') or datetime.now().strftime('%Y-%m-%dT%H:%M')).strip()
        lat_raw = (request.form.get('latitude') or '').strip()
        lon_raw = (request.form.get('longitude') or '').strip()

        if not title or not description or not location:
            return jsonify({'error': 'Title, description, and Nagpur location are required.'}), 400

        lat = float(lat_raw) if lat_raw else None
        lon = float(lon_raw) if lon_raw else None
        photo_file = _save_uploaded_image(request.files.get('photo'), UPLOAD_COMPLAINTS_DIR)
        now_ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        count = db.execute('SELECT COUNT(*) FROM complaints').fetchone()[0] + 1
        code = f'NGP-{datetime.now().year}-{count:04d}'

        cur = db.execute(
            """
            INSERT INTO complaints (
                complaint_code, user_id, title, category, description, location,
                latitude, longitude, photo_filename, incident_datetime, status,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Submitted', ?, ?)
            """,
            (
                code,
                session['user_id'],
                title,
                category,
                description,
                location,
                lat,
                lon,
                photo_file,
                incident_dt,
                now_ts,
                now_ts,
            ),
        )
        cid = cur.lastrowid
        db.execute(
            'INSERT INTO complaint_status_history (complaint_id, status, remarks, updated_by, created_at) VALUES (?, ?, ?, ?, ?)',
            (cid, 'Submitted', 'Complaint registered by citizen.', session.get('user_name', 'User'), now_ts),
        )
        db.execute(
            'INSERT INTO notifications (user_id, category, message, created_at) VALUES (?, ?, ?, ?)',
            (session['user_id'], 'Complaints', f'Your complaint {code} has been submitted.', now_ts),
        )
        db.commit()
        return jsonify({'ok': True, 'complaint': {'id': cid, 'complaint_code': code}}), 201

    # GET list (Admins see all; regular users see their own)
    category_filter = (request.args.get('category') or '').strip()
    status_filter = (request.args.get('status') or '').strip()

    clauses = []
    params = []
    if not _is_admin_user():
        clauses.append('user_id = ?')
        params.append(session['user_id'])
    if category_filter:
        clauses.append('category = ?')
        params.append(category_filter)
    if status_filter:
        clauses.append('status = ?')
        params.append(status_filter)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ''
    rows = db.execute(
        f'SELECT * FROM complaints {where_sql} ORDER BY id DESC',
        params,
    ).fetchall()
    return jsonify({'complaints': [dict(r) for r in rows]})


@app.route('/api/complaints/<int:complaint_id>')
def api_complaint_detail(complaint_id: int):
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401

    db = get_db()
    row = db.execute('SELECT * FROM complaints WHERE id = ?', (complaint_id,)).fetchone()
    if row is None:
        return jsonify({'error': 'Complaint not found'}), 404
    if not _is_admin_user() and row['user_id'] != session['user_id']:
        return jsonify({'error': 'Forbidden'}), 403

    complaint = dict(row)
    complaint['photo_url'] = (
        url_for('static', filename=f"uploads/complaints/{complaint['photo_filename']}")
        if complaint.get('photo_filename')
        else None
    )
    hist_rows = db.execute(
        'SELECT status, remarks, updated_by, created_at FROM complaint_status_history WHERE complaint_id = ? ORDER BY id DESC',
        (complaint_id,),
    ).fetchall()
    return jsonify({'complaint': complaint, 'history': [dict(h) for h in hist_rows]})


@app.route('/api/complaints/<int:complaint_id>/status', methods=['POST'])
def api_complaint_update_status(complaint_id: int):
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401
    if not _is_admin_user():
        return jsonify({'error': 'Administrator role required'}), 403

    payload = request.get_json(silent=True) or {}
    new_status = (payload.get('status') or '').strip()
    remarks = (payload.get('remarks') or '').strip()
    allowed_statuses = {'Submitted', 'Under Review', 'Assigned', 'In Progress', 'Resolved', 'Rejected'}
    if new_status not in allowed_statuses:
        return jsonify({'error': 'Invalid complaint status'}), 400

    db = get_db()
    row = db.execute('SELECT id, user_id, complaint_code FROM complaints WHERE id = ?', (complaint_id,)).fetchone()
    if row is None:
        return jsonify({'error': 'Complaint not found'}), 404

    now_ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    db.execute(
        'UPDATE complaints SET status = ?, resolution_remarks = ?, updated_at = ? WHERE id = ?',
        (new_status, remarks, now_ts, complaint_id),
    )
    db.execute(
        'INSERT INTO complaint_status_history (complaint_id, status, remarks, updated_by, created_at) VALUES (?, ?, ?, ?, ?)',
        (complaint_id, new_status, remarks or f'Status updated to {new_status}', session.get('user_name', 'Admin'), now_ts),
    )
    db.execute(
        'INSERT INTO notifications (user_id, category, message, created_at) VALUES (?, ?, ?, ?)',
        (row['user_id'], 'Complaints', f"Complaint {row['complaint_code']} status updated to {new_status}.", now_ts),
    )
    db.commit()
    return jsonify({'ok': True})


@app.route('/reports')
@login_required
def reports_page():
    return render_template('reports.html', user=current_session_user())


@app.route('/api/reports/generate')
def api_reports_generate():
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401
    category = (request.args.get('category') or 'overall').strip()
    range_key = (request.args.get('range') or '7d').strip()
    start_date = (request.args.get('start') or '').strip() or None
    end_date = (request.args.get('end') or '').strip() or None

    report = build_report_data(category, range_key, start_date, end_date, DB_PATH)
    db = get_db()
    db.execute(
        'INSERT INTO generated_reports (user_id, category, title, range_key, start_date, end_date, export_format, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
        (session['user_id'], category, report['title'], range_key, report['start_date'], report['end_date'], 'preview', report['generated_at']),
    )
    db.commit()
    return jsonify(report)


@app.route('/api/reports/export')
def api_reports_export():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    export_fmt = (request.args.get('format') or 'csv').lower()
    category = (request.args.get('category') or 'overall').strip()
    range_key = (request.args.get('range') or '7d').strip()
    start_date = (request.args.get('start') or '').strip() or None
    end_date = (request.args.get('end') or '').strip() or None

    report = build_report_data(category, range_key, start_date, end_date, DB_PATH)
    db = get_db()
    db.execute(
        'INSERT INTO generated_reports (user_id, category, title, range_key, start_date, end_date, export_format, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
        (session['user_id'], category, report['title'], range_key, report['start_date'], report['end_date'], export_fmt, report['generated_at']),
    )
    db.commit()

    if export_fmt == 'pdf':
        pdf_bytes = export_report_pdf(report)
        return Response(
            pdf_bytes,
            mimetype='application/pdf',
            headers={'Content-Disposition': f'attachment; filename=urbanpulse_{category}_report.pdf'},
        )

    csv_text = export_report_csv(report)
    return Response(
        csv_text,
        mimetype='text/csv',
        headers={'Content-Disposition': f'attachment; filename=urbanpulse_{category}_report.csv'},
    )


@app.route('/settings')
@login_required
def settings_page():
    user = current_session_user()
    db_user = get_db().execute('SELECT avatar_path FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    user['avatar_path'] = db_user['avatar_path'] if db_user else None
    settings = _get_or_create_settings(session['user_id'])
    return render_template('settings.html', user=user, settings=settings)


@app.route('/api/settings/profile', methods=['POST'])
def api_settings_profile():
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401
    name = (request.form.get('name') or '').strip()
    email = (request.form.get('email') or '').strip().lower()
    if len(name) < 2 or '@' not in email:
        return jsonify({'error': 'Please provide a valid name and email.'}), 400

    db = get_db()
    conflict = db.execute(
        'SELECT id FROM users WHERE email = ? AND id != ?', (email, session['user_id'])
    ).fetchone()
    if conflict:
        return jsonify({'error': 'That email is already registered to another account.'}), 400

    avatar_file = _save_uploaded_image(request.files.get('avatar'), UPLOAD_AVATARS_DIR)
    if avatar_file:
        db.execute(
            'UPDATE users SET name = ?, email = ?, avatar_path = ? WHERE id = ?',
            (name, email, avatar_file, session['user_id']),
        )
    else:
        db.execute(
            'UPDATE users SET name = ?, email = ? WHERE id = ?',
            (name, email, session['user_id']),
        )
    db.commit()
    session['user_name'] = name
    session['user_email'] = email
    return jsonify({
        'ok': True,
        'avatar_url': url_for('static', filename=f'uploads/avatars/{avatar_file}') if avatar_file else None,
    })


@app.route('/api/settings/password', methods=['POST'])
def api_settings_password():
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401
    payload = request.get_json(silent=True) or {}
    cur_pw = payload.get('current_password') or ''
    new_pw = payload.get('new_password') or ''
    confirm_pw = payload.get('confirm_password') or ''

    if len(new_pw) < 6:
        return jsonify({'error': 'New password must be at least 6 characters.'}), 400
    if new_pw != confirm_pw:
        return jsonify({'error': 'New passwords do not match.'}), 400

    db = get_db()
    row = db.execute('SELECT password_hash FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    if not row or not check_password_hash(row['password_hash'], cur_pw):
        return jsonify({'error': 'Current password is incorrect.'}), 400

    db.execute('UPDATE users SET password_hash = ? WHERE id = ?', (generate_password_hash(new_pw), session['user_id']))
    db.commit()
    return jsonify({'ok': True})


@app.route('/api/settings/preferences', methods=['POST'])
def api_settings_preferences():
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401
    payload = request.get_json(silent=True) or {}
    _get_or_create_settings(session['user_id'])
    db = get_db()
    db.execute(
        """
        UPDATE user_settings
        SET notif_complaints = ?, notif_air_quality = ?, notif_traffic = ?,
            notif_water = ?, notif_system = ?, default_city = 'Nagpur',
            date_format = ?, time_format = ?, dashboard_view = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE user_id = ?
        """,
        (
            1 if payload.get('notif_complaints') else 0,
            1 if payload.get('notif_air_quality') else 0,
            1 if payload.get('notif_traffic') else 0,
            1 if payload.get('notif_water') else 0,
            1 if payload.get('notif_system') else 0,
            (payload.get('date_format') or 'YYYY-MM-DD')[:20],
            (payload.get('time_format') or '12h')[:10],
            (payload.get('dashboard_view') or 'Overview')[:30],
            session['user_id'],
        ),
    )
    db.commit()
    return jsonify({'ok': True})


@app.route('/api/weather')
def api_weather():
    """Return live Nagpur weather and AQI using .env API keys (or safe fallback)."""
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401

    return jsonify(get_nagpur_weather_and_aqi())


# ---------------------------------------------------------------------------
# Practical RAG & OpenClaw Agent Bridge APIs (Nagpur)
# ---------------------------------------------------------------------------
def _is_authorized_for_agent_api() -> bool:
    if 'user_id' in session:
        return True
    configured_token = (os.environ.get('OPENCLAW_API_TOKEN') or '').strip()
    provided_token = (request.headers.get('X-OpenClaw-Token') or '').strip()
    return bool(configured_token and provided_token and configured_token == provided_token)


@app.route('/api/rag/status')
def api_rag_status():
    if not _is_authorized_for_agent_api():
        return jsonify({'error': 'Authentication required'}), 401
    return jsonify(get_rag_status(DB_PATH))


@app.route('/api/rag/query', methods=['POST'])
def api_rag_query():
    if not _is_authorized_for_agent_api():
        return jsonify({'error': 'Authentication required'}), 401
    payload = request.get_json(silent=True) or {}
    query = (payload.get('query') or payload.get('question') or '').strip()
    if not query:
        return jsonify({'error': 'Query text is required.'}), 400
    try:
        top_k = max(1, min(int(payload.get('top_k', 3)), 6))
    except (TypeError, ValueError):
        top_k = 3
    return jsonify(answer_with_rag(query, db_path=DB_PATH, top_k=top_k))


@app.route('/api/openclaw/tools')
def api_openclaw_tools():
    if not _is_authorized_for_agent_api():
        return jsonify({'error': 'Authentication required'}), 401
    return jsonify(get_openclaw_manifest())


@app.route('/api/openclaw/execute', methods=['POST'])
def api_openclaw_execute():
    if not _is_authorized_for_agent_api():
        return jsonify({'error': 'Authentication required'}), 401
    payload = request.get_json(silent=True) or {}
    action = (payload.get('action') or '').strip()
    params = payload.get('params') or {}
    body, status_code = execute_openclaw_action(action, params, DB_PATH)
    return jsonify(body), status_code


init_db()
init_history_tables(DB_PATH)
init_module_tables(DB_PATH)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', '5000'))
    app.run(host='127.0.0.1', port=port, debug=False)
