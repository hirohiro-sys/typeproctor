"""SQLite 저장소: 등록 템플릿, 대조 로그, 수집한 타자 데이터, 설정값."""
import json
import os
import sqlite3
from datetime import datetime

DB_PATH = os.environ.get("DB_PATH", os.path.join(os.path.dirname(__file__), "..", "data", "typeproctor.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS students (
    student_id TEXT PRIMARY KEY,
    template   TEXT NOT NULL,          -- 임베딩 평균 (JSON)
    n_samples  INTEGER NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS attempts (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id TEXT NOT NULL,
    distance   REAL NOT NULL,
    threshold  REAL NOT NULL,
    decision   TEXT NOT NULL,          -- 'OK' 또는 'REVIEW'
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS samples (     -- 동의를 받고 수집한 타자 데이터 (재학습용)
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    subject    TEXT NOT NULL,
    features   TEXT NOT NULL,          -- 31개 특징 (JSON)
    source     TEXT NOT NULL,          -- 'enroll' / 'verify' / 'collect'
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""


def now():
    return datetime.now().isoformat(timespec="seconds")


def connect():
    """요청마다 새 연결을 연다 (gunicorn 워커 여러 개에서도 안전). 테이블이 없으면 만든다."""
    os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


def get_setting(key, default=None):
    with connect() as con:
        r = con.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return json.loads(r["value"]) if r else default


def set_setting(key, value):
    with connect() as con:
        con.execute("INSERT OR REPLACE INTO settings(key, value) VALUES (?, ?)", (key, json.dumps(value)))


def save_template(student_id, template, n):
    with connect() as con:
        con.execute("INSERT OR REPLACE INTO students VALUES (?, ?, ?, ?)", (student_id, json.dumps(template), n, now()))


def get_template(student_id):
    with connect() as con:
        r = con.execute("SELECT template FROM students WHERE student_id=?", (student_id,)).fetchone()
        return json.loads(r["template"]) if r else None


def list_students():
    with connect() as con:
        rows = con.execute("SELECT student_id, n_samples, created_at FROM students ORDER BY created_at DESC")
        return [dict(r) for r in rows]


def log_attempt(student_id, distance, threshold, decision):
    with connect() as con:
        con.execute("INSERT INTO attempts(student_id, distance, threshold, decision, created_at) VALUES (?,?,?,?,?)",
                    (student_id, distance, threshold, decision, now()))


def list_attempts(limit=200):
    with connect() as con:
        return [dict(r) for r in con.execute("SELECT * FROM attempts ORDER BY id DESC LIMIT ?", (limit,))]


def save_sample(subject, features, source):
    with connect() as con:
        con.execute("INSERT INTO samples(subject, features, source, created_at) VALUES (?,?,?,?)",
                    (subject, json.dumps(features), source, now()))


def all_samples():
    with connect() as con:
        return [dict(r) for r in con.execute("SELECT * FROM samples ORDER BY subject, id")]


def count_samples(subject):
    with connect() as con:
        return con.execute("SELECT COUNT(*) FROM samples WHERE subject=?", (subject,)).fetchone()[0]
