"""SQLite storage and aggregation for probe samples."""

import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS samples (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    endpoint TEXT NOT NULL,
    block INTEGER NOT NULL,
    latency_ms REAL NOT NULL,
    captured_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


def connect(path):
    """Open a database handle and make sure the schema exists."""
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def record_sample(conn, endpoint, block, latency_ms):
    """Insert one latency observation for an endpoint."""
    with conn:
        conn.execute(
            "INSERT INTO samples (endpoint, block, latency_ms) VALUES (?, ?, ?)",
            (endpoint, int(block), float(latency_ms)),
        )


def summary(conn):
    """Aggregate samples per endpoint, ordered by endpoint URL."""
    rows = conn.execute(
        """
        SELECT endpoint,
               COUNT(*) AS samples,
               MIN(latency_ms) AS best_ms,
               AVG(latency_ms) AS mean_ms,
               MAX(block) AS head
        FROM samples
        GROUP BY endpoint
        ORDER BY endpoint
        """
    ).fetchall()
    return [dict(row) for row in rows]
