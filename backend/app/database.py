from __future__ import annotations

import hashlib
import secrets
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import get_settings
from .models import User

PBKDF2_ITERATIONS = 210_000


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def hash_password(password: str, salt: str | None = None) -> tuple[str, str]:
    password_salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        password_salt.encode("utf-8"),
        PBKDF2_ITERATIONS,
    ).hex()
    return password_salt, digest


def verify_password(password: str, salt: str, expected_hash: str) -> bool:
    _, digest = hash_password(password, salt)
    return secrets.compare_digest(digest, expected_hash)


class Database:
    def __init__(self, db_path: str) -> None:
        self.path = Path(db_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    username TEXT NOT NULL UNIQUE,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    jira_token TEXT,
                    role TEXT NOT NULL,
                    title TEXT NOT NULL,
                    avatar TEXT NOT NULL,
                    password_salt TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    last_login_at TEXT
                );

                CREATE TABLE IF NOT EXISTS sessions (
                    token TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    expires_at TEXT,
                    FOREIGN KEY(user_id) REFERENCES users(id)
                );

                CREATE TABLE IF NOT EXISTS dashboard_preferences (
                    user_id TEXT PRIMARY KEY,
                    theme TEXT NOT NULL DEFAULT 'dark',
                    chart_motion TEXT NOT NULL DEFAULT 'reduced',
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY(user_id) REFERENCES users(id)
                );
                """
            )

            # Lightweight migration for existing databases created before jira_token was added.
            user_columns = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(users)").fetchall()
            }
            if "jira_token" not in user_columns:
                connection.execute("ALTER TABLE users ADD COLUMN jira_token TEXT")

            user_count = connection.execute("SELECT COUNT(*) AS count FROM users").fetchone()["count"]
            if user_count == 0:
                salt, password_hash = hash_password("demo")
                now = _utc_now()
                connection.execute(
                    """
                    INSERT INTO users (
                        id, username, name, email, jira_token, role, title, avatar,
                        password_salt, password_hash, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        "",
                        "",
                        "",
                        "",
                        None,
                        "",
                        "",
                        "HN",
                        salt,
                        password_hash,
                        now,
                        now,
                    ),
                )
                connection.execute(
                    "INSERT INTO dashboard_preferences (user_id, theme, chart_motion, updated_at) VALUES (?, ?, ?, ?)",
                    ("", "dark", "reduced", now),
                )

    def authenticate(self, username: str, password: str) -> tuple[str, User] | None:
        normalized = username.strip().lower()
        for attempt in range(2):
            with self.connect() as connection:
                try:
                    row = connection.execute(
                        """
                        SELECT * FROM users
                        WHERE lower(username) = ? OR lower(email) = ? OR lower(name) = ?
                        """,
                        (normalized, normalized, normalized),
                    ).fetchone()
                except sqlite3.OperationalError as error:
                    if attempt == 0 and "no such table" in str(error).lower():
                        self.initialize()
                        continue
                    raise

                if row is None or not verify_password(password, row["password_salt"], row["password_hash"]):
                    return None
                token = secrets.token_urlsafe(32)
                now = _utc_now()
                connection.execute("INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, ?)", (token, row["id"], now))
                connection.execute("UPDATE users SET last_login_at = ?, updated_at = ? WHERE id = ?", (now, now, row["id"]))
                return token, self._row_to_user(row)

        return None

    def register_user(self, username: str, name: str, email: str, password: str) -> tuple[str, User]:
        normalized_username = username.strip()
        normalized_name = name.strip()
        normalized_email = email.strip().lower()
        if not normalized_username or not normalized_name or not normalized_email:
            raise ValueError("Username, name, and email are required")

        with self.connect() as connection:
            existing = connection.execute(
                """
                SELECT id FROM users
                WHERE lower(username) = ? OR lower(email) = ?
                """,
                (normalized_username.lower(), normalized_email),
            ).fetchone()
            if existing is not None:
                raise ValueError("Username or email already exists")

            user_id = f"user-{secrets.token_hex(6)}"
            salt, password_hash = hash_password(password)
            now = _utc_now()
            avatar = "".join(part[0] for part in normalized_name.split()[:2]).upper() or normalized_username[:2].upper()

            connection.execute(
                """
                INSERT INTO users (
                    id, username, name, email, jira_token, role, title, avatar,
                    password_salt, password_hash, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    normalized_username,
                    normalized_name,
                    normalized_email,
                    None,
                    "Member / Engineer",
                    "Software Quality Engineer",
                    avatar,
                    salt,
                    password_hash,
                    now,
                    now,
                ),
            )
            connection.execute(
                "INSERT INTO dashboard_preferences (user_id, theme, chart_motion, updated_at) VALUES (?, ?, ?, ?)",
                (user_id, "dark", "reduced", now),
            )

            created = connection.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            token = secrets.token_urlsafe(32)
            connection.execute("INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, ?)", (token, user_id, now))
            connection.execute("UPDATE users SET last_login_at = ?, updated_at = ? WHERE id = ?", (now, now, user_id))
            return token, self._row_to_user(created)

    def update_jira_token(self, user_id: str, jira_token: str) -> bool:
        now = _utc_now()
        with self.connect() as connection:
            cursor = connection.execute(
                "UPDATE users SET jira_token = ?, updated_at = ? WHERE id = ?",
                (jira_token, now, user_id),
            )
            return cursor.rowcount > 0

    def reset_password(self, username_or_email: str) -> str | None:
        normalized = username_or_email.strip().lower()
        if not normalized:
            return None

        with self.connect() as connection:
            row = connection.execute(
                """
                SELECT id FROM users
                WHERE lower(username) = ? OR lower(email) = ?
                """,
                (normalized, normalized),
            ).fetchone()
            if row is None:
                return None

            temporary_password = secrets.token_hex(4)
            salt, password_hash = hash_password(temporary_password)
            now = _utc_now()
            connection.execute(
                "UPDATE users SET password_salt = ?, password_hash = ?, updated_at = ? WHERE id = ?",
                (salt, password_hash, now, row["id"]),
            )
            connection.execute("DELETE FROM sessions WHERE user_id = ?", (row["id"],))
            return temporary_password

    def user_by_token(self, token: str) -> User | None:
        if not token:
            return None
        with self.connect() as connection:
            row = connection.execute(
                """
                SELECT users.* FROM sessions
                JOIN users ON users.id = sessions.user_id
                WHERE sessions.token = ?
                """,
                (token,),
            ).fetchone()
            return self._row_to_user(row) if row else None

    def logout(self, token: str) -> None:
        with self.connect() as connection:
            connection.execute("DELETE FROM sessions WHERE token = ?", (token,))

    def default_user(self) -> User:
        with self.connect() as connection:
            row = connection.execute("SELECT * FROM users ORDER BY created_at LIMIT 1").fetchone()
            if row is None:
                raise RuntimeError("database was not initialized with a default user")
            return self._row_to_user(row)

    @staticmethod
    def _row_to_user(row: sqlite3.Row | dict[str, Any]) -> User:
        return User(
            id=row["id"],
            name=row["name"],
            email=row["email"],
            role=row["role"],
            title=row["title"],
            avatar=row["avatar"],
        )


db = Database(get_settings().database_url)
