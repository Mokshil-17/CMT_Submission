"""SQLite storage for staff decisions. Drafts are NOT stored here: they stay in drafts.jsonl.

decisions         one current decision per application
decision_history  append-only log of every change (who, when, old -> new, reason)
"""
import sqlite3
from datetime import datetime, timezone

DECISIONS = {"book_induction": "Book an induction",
             "more_info": "Ask for more information",
             "decline": "Decline"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS decisions (
    application_id TEXT PRIMARY KEY,
    decision       TEXT NOT NULL,
    reason         TEXT NOT NULL DEFAULT '',
    reviewer       TEXT NOT NULL,
    decided_at     TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS decision_history (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    application_id TEXT NOT NULL,
    old_decision   TEXT,
    new_decision   TEXT NOT NULL,
    reason         TEXT NOT NULL DEFAULT '',
    reviewer       TEXT NOT NULL,
    changed_at     TEXT NOT NULL
);
"""


def connect(path):
    """Open the database (creating tables if needed); rows behave like dicts."""
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def validate(decision, reviewer, reason):
    """Return an error message, or None if the decision can be saved."""
    if decision not in DECISIONS:
        return "Choose a decision."
    if not reviewer.strip():
        return "Enter your name as reviewer."
    if decision == "decline" and not reason.strip():
        return "A reason is required to decline."
    return None


def record_decision(conn, application_id, decision, reviewer, reason):
    """Save the current decision and append a history row, in one transaction."""
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    old = get_decision(conn, application_id)
    with conn:
        conn.execute(
            "INSERT INTO decisions (application_id, decision, reason, reviewer, decided_at) "
            "VALUES (?, ?, ?, ?, ?) ON CONFLICT(application_id) DO UPDATE SET "
            "decision=excluded.decision, reason=excluded.reason, reviewer=excluded.reviewer, "
            "decided_at=excluded.decided_at",
            (application_id, decision, reason.strip(), reviewer.strip(), now))
        conn.execute(
            "INSERT INTO decision_history (application_id, old_decision, new_decision, reason, "
            "reviewer, changed_at) VALUES (?, ?, ?, ?, ?, ?)",
            (application_id, old["decision"] if old else None, decision, reason.strip(),
             reviewer.strip(), now))


def get_decision(conn, application_id):
    """Current decision row for one application, or None."""
    return conn.execute("SELECT * FROM decisions WHERE application_id = ?",
                        (application_id,)).fetchone()


def all_decisions(conn):
    """{application_id: row} for every decided application."""
    return {row["application_id"]: row for row in conn.execute("SELECT * FROM decisions")}


def history(conn, application_id):
    """All changes for one application, newest first."""
    return conn.execute("SELECT * FROM decision_history WHERE application_id = ? "
                        "ORDER BY id DESC", (application_id,)).fetchall()
