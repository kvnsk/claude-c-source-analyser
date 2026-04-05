"""SQLite schema and connection helpers."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "analysis.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS analysis_runs (
  id TEXT PRIMARY KEY,
  project_path TEXT NOT NULL,
  timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
  status TEXT DEFAULT 'queued',
  total_files INTEGER,
  total_issues INTEGER,
  duration_seconds REAL
);

CREATE TABLE IF NOT EXISTS files (
  id TEXT PRIMARY KEY,
  analysis_id TEXT NOT NULL,
  file_path TEXT NOT NULL,
  file_size INTEGER,
  lines_of_code INTEGER,
  last_analyzed DATETIME,
  FOREIGN KEY(analysis_id) REFERENCES analysis_runs(id),
  UNIQUE(file_path, analysis_id)
);

CREATE TABLE IF NOT EXISTS issues (
  id TEXT PRIMARY KEY,
  analysis_id TEXT NOT NULL,
  file_id TEXT NOT NULL,
  tool TEXT NOT NULL,
  severity TEXT NOT NULL,
  category TEXT NOT NULL,
  line_number INTEGER,
  column_number INTEGER,
  message TEXT NOT NULL,
  suggestion TEXT,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY(analysis_id) REFERENCES analysis_runs(id),
  FOREIGN KEY(file_id) REFERENCES files(id)
);

CREATE INDEX IF NOT EXISTS idx_issues_analysis ON issues(analysis_id);
CREATE INDEX IF NOT EXISTS idx_issues_file ON issues(file_id);
CREATE INDEX IF NOT EXISTS idx_issues_tool ON issues(tool);
CREATE INDEX IF NOT EXISTS idx_issues_severity ON issues(severity);
CREATE INDEX IF NOT EXISTS idx_files_analysis ON files(analysis_id);
"""


def ensure_data_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def _migrate(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute("PRAGMA table_info(files)")
    cols = {row[1] for row in cur.fetchall()}
    if "mtime_ns" not in cols:
        conn.execute("ALTER TABLE files ADD COLUMN mtime_ns INTEGER")
    cur.execute("PRAGMA table_info(analysis_runs)")
    rcols = {row[1] for row in cur.fetchall()}
    if "tools_used" not in rcols:
        conn.execute("ALTER TABLE analysis_runs ADD COLUMN tools_used TEXT")


def init_db() -> None:
    ensure_data_dir()
    with sqlite3.connect(DB_PATH) as conn:
        conn.executescript(SCHEMA)
        _migrate(conn)
        conn.commit()


@contextmanager
def get_connection():
    ensure_data_dir()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()
