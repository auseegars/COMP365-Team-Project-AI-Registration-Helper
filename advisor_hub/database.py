"""Local SQLite accounts and revocable, time-limited server-side sessions."""
from contextlib import contextmanager
import hashlib
import hmac
import os
from pathlib import Path
import re
import secrets
import sqlite3
from time import time

from advisor_hub.access import Identity

DEFAULT_DATABASE = Path(__file__).resolve().parent / "runtime" / "aggies.sqlite3"
ITERATIONS = 600_000
IDLE_SECONDS = 30 * 60
SESSION_SECONDS = 8 * 60 * 60
USERNAME = re.compile(r"[a-z0-9_]{1,64}")
ACCOUNT_LIMIT = 5
ACCOUNT_WINDOW = 15 * 60
GLOBAL_LIMIT = 30
GLOBAL_WINDOW = 60

SCHEMA = """
CREATE TABLE IF NOT EXISTS students (
    id TEXT PRIMARY KEY NOT NULL
);
CREATE TABLE IF NOT EXISTS accounts (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    role TEXT NOT NULL CHECK (role IN ('student', 'advisor')),
    student_id TEXT UNIQUE REFERENCES students(id),
    salt BLOB NOT NULL CHECK (length(salt) = 16),
    password_hash BLOB NOT NULL CHECK (length(password_hash) = 32),
    iterations INTEGER NOT NULL CHECK (iterations >= 600000),
    CHECK ((role = 'student' AND student_id IS NOT NULL)
           OR (role = 'advisor' AND student_id IS NULL))
);
CREATE TABLE IF NOT EXISTS assignments (
    advisor_id INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    student_id TEXT NOT NULL REFERENCES students(id),
    PRIMARY KEY (advisor_id, student_id)
);
CREATE TABLE IF NOT EXISTS sessions (
    token_digest BLOB PRIMARY KEY NOT NULL,
    account_id INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    issued_at INTEGER NOT NULL,
    last_seen INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS login_limits (
    subject TEXT PRIMARY KEY NOT NULL,
    failures INTEGER NOT NULL,
    expires_at INTEGER NOT NULL
);
"""


def password_hash(password, salt, iterations=ITERATIONS):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)


def token_digest(token):
    if not isinstance(token, str) or len(token) != 43:
        return None
    return hashlib.sha256(token.encode("utf-8")).digest()


class Database:
    schema = SCHEMA

    def __init__(self, path=None):
        self.path = Path(path or os.environ.get("AGGIES_DB_PATH") or DEFAULT_DATABASE)

    def connect(self):
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    @contextmanager
    def transaction(self, *, write=False):
        conn = self.connect()
        try:
            conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            with conn:
                yield conn
        finally:
            conn.close()

    def initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        conn = self.connect()
        try:
            conn.execute("PRAGMA journal_mode = WAL")
            conn.executescript(self.schema)
        finally:
            conn.close()

    def provision(self, students, accounts, assignments):
        """Administrative bootstrap. The web application never calls this method."""
        prepared = []
        for username, role, student_id, password in accounts:
            if not USERNAME.fullmatch(username) or not 12 <= len(password) <= 128:
                raise ValueError("Use a valid username and a password of 12 to 128 characters.")
            salt = secrets.token_bytes(16)
            prepared.append((username, role, student_id, salt, password_hash(password, salt), ITERATIONS))
        with self.transaction(write=True) as conn:
            conn.executemany("INSERT OR IGNORE INTO students VALUES (?)", ((student,) for student in students))
            for values in prepared:
                username, role, student_id = values[:3]
                existing = conn.execute(
                    "SELECT id, role, student_id FROM accounts WHERE username = ?", (username,)
                ).fetchone()
                if existing:
                    if (existing["role"], existing["student_id"]) != (role, student_id):
                        raise ValueError("Existing account has a different role or student mapping.")
                    conn.execute(
                        "UPDATE accounts SET salt = ?, password_hash = ?, iterations = ? WHERE id = ?",
                        (*values[3:], existing["id"]),
                    )
                    conn.execute("DELETE FROM sessions WHERE account_id = ?", (existing["id"],))
                else:
                    conn.execute("""INSERT INTO accounts
                                 (username, role, student_id, salt, password_hash, iterations)
                                 VALUES (?, ?, ?, ?, ?, ?)""", values)
            for username, student_id in assignments:
                advisor = conn.execute(
                    "SELECT id FROM accounts WHERE username = ? AND role = 'advisor'", (username,)
                ).fetchone()
                if advisor is None:
                    raise ValueError("Assignment requires an advisor account.")
                conn.execute("INSERT OR IGNORE INTO assignments VALUES (?, ?)", (advisor["id"], student_id))

    def login(self, username, password):
        if not isinstance(username, str) or not isinstance(password, str):
            return None
        username = username.strip().lower()
        if not USERNAME.fullmatch(username) or not 1 <= len(password) <= 128:
            return None
        now = int(time())
        limits = ((f"user:{username}", ACCOUNT_LIMIT, ACCOUNT_WINDOW),
                  ("global", GLOBAL_LIMIT, GLOBAL_WINDOW))
        with self.transaction(write=True) as conn:
            conn.execute("DELETE FROM login_limits WHERE expires_at <= ?", (now,))
            for subject, limit, _ in limits:
                count = conn.execute("SELECT failures FROM login_limits WHERE subject = ?", (subject,)).fetchone()
                if count and count["failures"] >= limit:
                    return None
            account = conn.execute("SELECT * FROM accounts WHERE username = ?", (username,)).fetchone()
            salt, iterations = (account["salt"], account["iterations"]) if account else (bytes(16), ITERATIONS)
            candidate = password_hash(password, salt, iterations)
            if account is None or not hmac.compare_digest(candidate, account["password_hash"]):
                for subject, _, window in limits:
                    conn.execute("""
                        INSERT INTO login_limits VALUES (?, 1, ?)
                        ON CONFLICT(subject) DO UPDATE SET failures = failures + 1
                    """, (subject, now + window))
                return None
            conn.execute("DELETE FROM login_limits WHERE subject = ?", (limits[0][0],))
            conn.execute("DELETE FROM sessions WHERE last_seen <= ? OR issued_at <= ?",
                         (now - IDLE_SECONDS, now - SESSION_SECONDS))
            token = secrets.token_urlsafe(32)
            conn.execute("INSERT INTO sessions VALUES (?, ?, ?, ?)",
                         (token_digest(token), account["id"], now, now))
            return token

    @staticmethod
    def identity(conn, token):
        digest = token_digest(token)
        if digest is None:
            return None
        now = int(time())
        row = conn.execute("""
            SELECT a.id, a.username, a.role, a.student_id
            FROM sessions s JOIN accounts a ON s.account_id = a.id
            WHERE s.token_digest = ? AND s.issued_at > ? AND s.last_seen > ?
        """, (digest, now - SESSION_SECONDS, now - IDLE_SECONDS)).fetchone()
        return Identity(*row) if row else None

    def current_identity(self, token, *, touch=False):
        with self.transaction(write=touch) as conn:
            viewer = self.identity(conn, token)
            if touch and viewer is not None:
                conn.execute("UPDATE sessions SET last_seen = MAX(last_seen, ?) WHERE token_digest = ?",
                             (int(time()), token_digest(token)))
            return viewer

    def logout(self, token):
        with self.transaction(write=True) as conn:
            conn.execute("DELETE FROM sessions WHERE token_digest = ?", (token_digest(token),))
