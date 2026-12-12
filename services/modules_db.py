"""Extended SQLite schema helpers for UrbanPulse AI modules.

Safely adds new tables/columns without deleting existing records.
"""

import sqlite3
from pathlib import Path

from werkzeug.security import generate_password_hash


def init_module_tables(db_path: Path) -> None:
    """Create tables for Settings, Complaints, Chat, Predictions, Reports, and Notifications."""
    conn = sqlite3.connect(str(db_path))

    # Safely add avatar_path column to existing users table if missing
    existing_cols = {
        row[1] for row in conn.execute('PRAGMA table_info(users)').fetchall()
    }
    if 'avatar_path' not in existing_cols:
        conn.execute('ALTER TABLE users ADD COLUMN avatar_path TEXT')

    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS user_settings (
            user_id INTEGER PRIMARY KEY,
            notif_complaints INTEGER NOT NULL DEFAULT 1,
            notif_air_quality INTEGER NOT NULL DEFAULT 1,
            notif_traffic INTEGER NOT NULL DEFAULT 1,
            notif_water INTEGER NOT NULL DEFAULT 1,
            notif_system INTEGER NOT NULL DEFAULT 1,
            default_city TEXT NOT NULL DEFAULT 'Nagpur',
            date_format TEXT NOT NULL DEFAULT 'YYYY-MM-DD',
            time_format TEXT NOT NULL DEFAULT '12h',
            dashboard_view TEXT NOT NULL DEFAULT 'Overview',
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            complaint_code TEXT NOT NULL UNIQUE,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            location TEXT NOT NULL,
            latitude REAL,
            longitude REAL,
            photo_filename TEXT,
            incident_datetime TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Submitted',
            resolution_remarks TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS complaint_status_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            complaint_id INTEGER NOT NULL,
            status TEXT NOT NULL,
            remarks TEXT,
            updated_by TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (complaint_id) REFERENCES complaints(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            message TEXT NOT NULL,
            data_source TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS actual_readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            city TEXT NOT NULL DEFAULT 'Nagpur',
            location TEXT NOT NULL,
            category TEXT NOT NULL,
            metric TEXT NOT NULL,
            value REAL NOT NULL,
            unit TEXT NOT NULL,
            source TEXT NOT NULL,
            data_quality TEXT NOT NULL,
            recorded_at TEXT NOT NULL,
            UNIQUE(city, location, metric, recorded_at, data_quality)
        );

        CREATE TABLE IF NOT EXISTS prediction_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            category TEXT NOT NULL,
            location TEXT NOT NULL,
            horizon_days INTEGER NOT NULL,
            horizon_label TEXT,
            model_name TEXT NOT NULL,
            model_version TEXT,
            mae REAL,
            rmse REAL,
            r2_score REAL,
            accuracy_score REAL,
            data_quality TEXT,
            evaluation_json TEXT,
            insight_text TEXT,
            source_info TEXT NOT NULL,
            predicted_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS generated_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            title TEXT NOT NULL,
            range_key TEXT NOT NULL,
            start_date TEXT,
            end_date TEXT,
            export_format TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            message TEXT NOT NULL,
            is_read INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        """
    )

    # Ensure a dedicated demo administrator account exists without altering existing users
    conn.execute(
        'INSERT OR IGNORE INTO users (name, email, role, password_hash) VALUES (?, ?, ?, ?)',
        (
            'Nagpur Admin',
            'admin@urbanpulse.ai',
            'Civic Administrator',
            generate_password_hash('Admin@2026'),
        ),
    )

    # Safely add extended prediction_records columns for existing databases
    pred_cols = {
        row[1] for row in conn.execute('PRAGMA table_info(prediction_records)').fetchall()
    }
    extra_pred_cols = {
        'horizon_label': 'TEXT',
        'model_version': 'TEXT',
        'r2_score': 'REAL',
        'accuracy_score': 'REAL',
        'data_quality': 'TEXT',
        'evaluation_json': 'TEXT',
        'insight_text': 'TEXT',
    }
    for col_name, col_type in extra_pred_cols.items():
        if col_name not in pred_cols:
            conn.execute(f'ALTER TABLE prediction_records ADD COLUMN {col_name} {col_type}')

    conn.commit()
    conn.close()
