"""UrbanPulse AI Flask application integrating existing Home Page with Flask auth & Dashboard."""

import os
import sqlite3
from functools import wraps
from pathlib import Path

from flask import (
    Flask,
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

from services.assistant import generate_city_insight
from services.nagpur_data import (
    get_analytics_data,
    get_city_map_data,
    get_dashboard_metrics,
    init_history_tables,
)
from services.weather import get_nagpur_weather_and_aqi

BASE_DIR = Path(__file__).resolve().parent
DIST_DIR = BASE_DIR / 'dist'
DB_PATH = BASE_DIR / 'urbanpulse.db'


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
    """Modular JSON endpoint powering the Ask UrbanPulse AI card."""
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401

    payload = request.get_json(silent=True) or {}
    question = payload.get('question', '')
    return jsonify(generate_city_insight(question))


@app.route('/api/weather')
def api_weather():
    """Return live Nagpur weather and AQI using .env API keys (or safe fallback)."""
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401

    return jsonify(get_nagpur_weather_and_aqi())


init_db()
init_history_tables(DB_PATH)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', '5000'))
    app.run(host='127.0.0.1', port=port, debug=False)
