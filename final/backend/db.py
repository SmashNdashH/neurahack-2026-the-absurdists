import json
import sqlite3
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

from .config import DB_PATH, DEFAULT_AS_OF_TS

_DB_LOCK = threading.RLock()
_STATE_VERSION = 1


def get_state_version() -> int:
    with _DB_LOCK:
        return _STATE_VERSION


def bump_state_version() -> int:
    global _STATE_VERSION
    with _DB_LOCK:
        _STATE_VERSION += 1
        return _STATE_VERSION


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), check_same_thread=False, timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS system_state (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dma_master (
    dma_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    zone_code TEXT NOT NULL,
    centroid_lat REAL NOT NULL,
    centroid_lon REAL NOT NULL,
    population_est INTEGER DEFAULT 0,
    pipe_km_est REAL DEFAULT 0.0,
    parent_dma_id TEXT
);

CREATE TABLE IF NOT EXISTS dma_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dma_id TEXT NOT NULL,
    ts TEXT NOT NULL,
    metered_consumption_kl REAL NOT NULL,
    night_flow_kl_h REAL NOT NULL,
    inflow_kl REAL NOT NULL,
    data_quality_flags TEXT NOT NULL,
    ground_truth_tag TEXT,
    is_synthetic_baseline INTEGER NOT NULL DEFAULT 0,
    overlay_ts TEXT,
    source_tag TEXT NOT NULL DEFAULT 'starter',
    UNIQUE(dma_id, ts, source_tag)
);

CREATE TABLE IF NOT EXISTS pressure_events (
    event_id TEXT PRIMARY KEY,
    dma_id TEXT NOT NULL,
    ts_start TEXT NOT NULL,
    ts_end TEXT,
    severity TEXT NOT NULL,
    pressure_kpa REAL NOT NULL,
    sensor_id TEXT,
    feed_status TEXT NOT NULL DEFAULT 'live'
);

CREATE TABLE IF NOT EXISTS sensor_status (
    sensor_id TEXT PRIMARY KEY,
    dma_id TEXT NOT NULL,
    feed_status TEXT NOT NULL,
    last_live_at TEXT NOT NULL,
    overlay_ts TEXT
);

CREATE TABLE IF NOT EXISTS citizen_reports (
    report_id TEXT PRIMARY KEY,
    ts TEXT NOT NULL,
    channel TEXT NOT NULL,
    text TEXT NOT NULL,
    language TEXT NOT NULL,
    landmark TEXT,
    dma_id_hint TEXT,
    lat REAL,
    lon REAL,
    duplicate_of TEXT,
    source_tag TEXT NOT NULL DEFAULT 'starter'
);

CREATE TABLE IF NOT EXISTS work_orders (
    wo_id TEXT PRIMARY KEY,
    dma_id TEXT NOT NULL,
    opened_at TEXT NOT NULL,
    type TEXT NOT NULL,
    status TEXT NOT NULL,
    priority_hint TEXT DEFAULT 'medium',
    sla_hours_remaining REAL DEFAULT 48.0,
    assignee_role TEXT,
    closed_at TEXT,
    resolution_code TEXT,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS case_audit (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    wo_id TEXT NOT NULL,
    ts TEXT NOT NULL,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    from_status TEXT,
    to_status TEXT,
    assignee_role TEXT,
    resolution_code TEXT,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS critical_sites (
    site_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    site_type TEXT NOT NULL,
    dma_id TEXT NOT NULL,
    lat REAL NOT NULL,
    lon REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS crews (
    crew_id TEXT PRIMARY KEY,
    crew_name TEXT NOT NULL,
    crew_type TEXT NOT NULL,
    assignee_role TEXT,
    shift TEXT NOT NULL,
    shift_start TEXT NOT NULL,
    shift_end TEXT NOT NULL,
    status TEXT NOT NULL,
    base_zone_code TEXT,
    max_jobs_per_shift INTEGER DEFAULT 2
);

CREATE TABLE IF NOT EXISTS landmark_gazetteer (
    landmark_id TEXT PRIMARY KEY,
    landmark TEXT NOT NULL,
    aliases TEXT NOT NULL,
    dma_id TEXT NOT NULL,
    lat REAL NOT NULL,
    lon REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS ingest_rejections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    source_file TEXT NOT NULL,
    row_number INTEGER NOT NULL,
    raw_row TEXT NOT NULL,
    errors TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_dma_metrics_dma_ts ON dma_metrics(dma_id, ts);
CREATE INDEX IF NOT EXISTS idx_reports_ts ON citizen_reports(ts);
CREATE INDEX IF NOT EXISTS idx_audit_wo ON case_audit(wo_id, ts);
"""


def init_db(db_path: Path = DB_PATH) -> None:
    with _DB_LOCK:
        conn = get_connection(db_path)
        try:
            conn.executescript(SCHEMA_SQL)
            conn.execute(
                "INSERT OR IGNORE INTO system_state(key, value) VALUES (?, ?)",
                ("global_ingest_status", "ok"),
            )
            conn.execute(
                "INSERT OR IGNORE INTO system_state(key, value) VALUES (?, ?)",
                ("active_scenarios", "[]"),
            )
            conn.execute(
                "INSERT OR IGNORE INTO system_state(key, value) VALUES (?, ?)",
                ("as_of_ts", DEFAULT_AS_OF_TS),
            )
            conn.commit()
        finally:
            conn.close()


def clear_all_tables(db_path: Path = DB_PATH) -> None:
    with _DB_LOCK:
        conn = get_connection(db_path)
        try:
            for tbl in [
                "case_audit",
                "ingest_rejections",
                "work_orders",
                "citizen_reports",
                "sensor_status",
                "pressure_events",
                "dma_metrics",
                "critical_sites",
                "crews",
                "landmark_gazetteer",
                "dma_master",
            ]:
                conn.execute(f"DELETE FROM {tbl}")
            conn.execute("UPDATE system_state SET value = 'ok' WHERE key = 'global_ingest_status'")
            conn.execute("UPDATE system_state SET value = '[]' WHERE key = 'active_scenarios'")
            conn.execute("UPDATE system_state SET value = ? WHERE key = 'as_of_ts'", (DEFAULT_AS_OF_TS,))
            conn.commit()
        finally:
            conn.close()


def get_state(key: str, default: str = "", db_path: Path = DB_PATH) -> str:
    with _DB_LOCK:
        conn = get_connection(db_path)
        try:
            row = conn.execute("SELECT value FROM system_state WHERE key = ?", (key,)).fetchone()
            return row["value"] if row else default
        finally:
            conn.close()


def set_state(key: str, value: str, db_path: Path = DB_PATH) -> None:
    with _DB_LOCK:
        conn = get_connection(db_path)
        try:
            conn.execute(
                "INSERT INTO system_state(key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, value),
            )
            conn.commit()
        finally:
            conn.close()


def get_active_scenarios(db_path: Path = DB_PATH) -> List[str]:
    raw = get_state("active_scenarios", "[]", db_path)
    try:
        return json.loads(raw)
    except Exception:
        return []


def record_active_scenario(scenario_id: str, db_path: Path = DB_PATH) -> List[str]:
    curr = get_active_scenarios(db_path)
    if scenario_id not in curr:
        curr.append(scenario_id)
    set_state("active_scenarios", json.dumps(curr), db_path)
    return curr


def fetch_all(sql: str, params: tuple = (), db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    with _DB_LOCK:
        conn = get_connection(db_path)
        try:
            rows = conn.execute(sql, params).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()


def fetch_one(sql: str, params: tuple = (), db_path: Path = DB_PATH) -> Optional[Dict[str, Any]]:
    with _DB_LOCK:
        conn = get_connection(db_path)
        try:
            row = conn.execute(sql, params).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()
