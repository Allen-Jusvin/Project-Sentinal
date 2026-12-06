
import sqlite3
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATABASE_PATH = PROJECT_ROOT / "sentinel.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    with get_connection() as connection:

        # INCIDENTS TABLE
        connection.execute("""
            CREATE TABLE IF NOT EXISTS incidents (
                id TEXT PRIMARY KEY,
                type TEXT NOT NULL,
                severity TEXT NOT NULL,
                status TEXT NOT NULL,
                started_at TEXT NOT NULL,
                last_seen_at TEXT NOT NULL,
                resolved_at TEXT,
                occurrences INTEGER DEFAULT 1,
                evidence TEXT
            )
        """)

        # INCIDENT EVENTS TABLE
        connection.execute("""
            CREATE TABLE IF NOT EXISTS incident_events (
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                event_time TEXT NOT NULL,
                details TEXT,
                FOREIGN KEY (incident_id) REFERENCES incidents(id)
            )
        """)

        # INVESTIGATIONS TABLE
        connection.execute("""
            CREATE TABLE IF NOT EXISTS investigations (
                investigation_id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_id TEXT NOT NULL,
                investigated_at TEXT NOT NULL,
                report TEXT NOT NULL,
                model TEXT,
                usage TEXT,
                stage TEXT NOT NULL DEFAULT 'unknown',
                FOREIGN KEY (incident_id) REFERENCES incidents(id)
            )
        """)

        # SAFE DATABASE MIGRATION
        # Add stage column to existing databases if it doesn't exist.

        columns = connection.execute(
            "PRAGMA table_info(investigations)"
        ).fetchall()

        column_names = {
            column["name"] for column in columns
        }

        if "stage" not in column_names:
            connection.execute("""
                ALTER TABLE investigations
                ADD COLUMN stage TEXT NOT NULL DEFAULT 'unknown'
            """)

        # MONITORING SNAPSHOTS TABLE
        connection.execute("""
            CREATE TABLE IF NOT EXISTS monitoring_snapshots (
                snapshot_id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                application TEXT NOT NULL,
                health_reachable INTEGER,
                health_healthy INTEGER,
                http_status INTEGER,
                health_details TEXT,
                metrics TEXT,
                incident_id TEXT,
                FOREIGN KEY (incident_id) REFERENCES incidents(id)
            )
        """)

        # SNAPSHOT INDEX
        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_snapshots_incident
            ON monitoring_snapshots(incident_id)
        """)

        # RECOVERY APPROVALS TABLE
        connection.execute("""
            CREATE TABLE IF NOT EXISTS recovery_approvals (
                approval_id TEXT PRIMARY KEY,
                incident_id TEXT NOT NULL,
                action TEXT NOT NULL,
                target TEXT NOT NULL,
                status TEXT NOT NULL,
                requested_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                decided_at TEXT,
                decided_by TEXT,
                decision_reason TEXT,
                FOREIGN KEY (incident_id) REFERENCES incidents(id)
            )
        """)

        # APPROVAL INDEX
        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_approvals_incident
            ON recovery_approvals(incident_id)
        """)

        connection.commit()
