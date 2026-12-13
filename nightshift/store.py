"""Local state. SQLite keeps queue edits atomic while a runner is active."""

import contextlib
import json
import os
from pathlib import Path
import sqlite3
from datetime import datetime, timezone


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect(root):
    root = Path(root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(root / "state.db", timeout=10)
    connection.row_factory = sqlite3.Row
    connection.executescript("""
        CREATE TABLE IF NOT EXISTS tasks (
            id TEXT PRIMARY KEY, repo TEXT NOT NULL, title TEXT NOT NULL,
            goal TEXT NOT NULL, evidence TEXT NOT NULL, kind TEXT NOT NULL,
            status TEXT NOT NULL, check_json TEXT NOT NULL, created TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS task_briefs (
            task_id TEXT PRIMARY KEY, instructions TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY, run_id TEXT NOT NULL, task_id TEXT NOT NULL,
            result_json TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS runs (
            id TEXT PRIMARY KEY, started TEXT NOT NULL, ended TEXT,
            status TEXT NOT NULL, reason TEXT NOT NULL, max_tasks INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS lessons (
            id INTEGER PRIMARY KEY, task_id TEXT NOT NULL, text TEXT NOT NULL,
            evidence TEXT NOT NULL, created TEXT NOT NULL
        );
    """)
    return connection


def tasks(db):
    return [dict(row) | {"check": json.loads(row["check_json"])}
            for row in db.execute("SELECT * FROM tasks ORDER BY created, id")]


def add_task(db, task):
    with db:
        cursor = db.execute(
            "INSERT OR IGNORE INTO tasks VALUES (?,?,?,?,?,?,?,?,?)",
            (task["id"], task["repo"], task["title"], task["goal"],
             task.get("evidence", "User-provided task"), task.get("kind", "idea"),
             "proposed", json.dumps(task.get("check", [])), now()))
        if cursor.rowcount and task.get("brief"):
            db.execute("INSERT INTO task_briefs VALUES (?,?)", (task["id"], task["brief"]))
    return cursor.rowcount == 1


def set_status(db, task_id, status):
    with db:
        db.execute("UPDATE tasks SET status=? WHERE id=?", (status, task_id))


def record(db, run_id, task_id, result):
    with db:
        db.execute("INSERT INTO attempts (run_id,task_id,result_json) VALUES (?,?,?)",
                   (run_id, task_id, json.dumps(result)))
        db.execute("UPDATE tasks SET status=? WHERE id=?", (result["status"], task_id))


def json_write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


@contextlib.contextmanager
def runner_lock(root):
    """The OS releases this lock on crash; the file itself is intentionally kept."""
    path = Path(root) / "runner.lock"
    with path.open("a+b") as handle:
        if path.stat().st_size == 0:
            handle.write(b"0")
            handle.flush()
        handle.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise ValueError("A Nightshift runner is already active for this state directory.") from error
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_UN)
