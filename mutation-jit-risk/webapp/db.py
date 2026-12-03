"""Tiny SQLite store for users and analysis jobs (no ORM needed)."""
from __future__ import annotations

import sqlite3
import time
from pathlib import Path

from werkzeug.security import check_password_hash, generate_password_hash

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE NOT NULL,
    company TEXT NOT NULL,
    pw_hash TEXT NOT NULL,
    created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    project TEXT NOT NULL,
    filename TEXT NOT NULL,
    options TEXT NOT NULL,
    created REAL NOT NULL
);
"""


class DB:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._c() as c:
            c.executescript(SCHEMA)

    def _c(self):
        c = sqlite3.connect(self.path, timeout=10)
        c.row_factory = sqlite3.Row
        return c

    # users ---------------------------------------------------------------------------------
    def create_user(self, email: str, company: str, password: str) -> int:
        with self._c() as c:
            cur = c.execute("INSERT INTO users(email, company, pw_hash, created) VALUES (?,?,?,?)",
                            (email.lower().strip(), company.strip(),
                             generate_password_hash(password), time.time()))
            return cur.lastrowid

    def check_login(self, email: str, password: str):
        with self._c() as c:
            u = c.execute("SELECT * FROM users WHERE email=?", (email.lower().strip(),)).fetchone()
        return u if u and check_password_hash(u["pw_hash"], password) else None

    def user(self, uid: int):
        with self._c() as c:
            return c.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()

    # jobs ----------------------------------------------------------------------------------
    def add_job(self, jid: str, uid: int, project: str, filename: str, options: str) -> None:
        with self._c() as c:
            c.execute("INSERT INTO jobs VALUES (?,?,?,?,?,?)",
                      (jid, uid, project, filename, options, time.time()))

    def jobs_for(self, uid: int):
        with self._c() as c:
            return c.execute("SELECT * FROM jobs WHERE user_id=? ORDER BY created DESC",
                             (uid,)).fetchall()

    def job(self, jid: str, uid: int):
        """Only returns the job if it belongs to this user (tenant isolation)."""
        with self._c() as c:
            return c.execute("SELECT * FROM jobs WHERE id=? AND user_id=?", (jid, uid)).fetchone()

    def delete_job(self, jid: str, uid: int) -> None:
        with self._c() as c:
            c.execute("DELETE FROM jobs WHERE id=? AND user_id=?", (jid, uid))
