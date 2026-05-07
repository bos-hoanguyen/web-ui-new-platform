"""Database models and connection."""

from datetime import datetime
from pathlib import Path

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, UniqueConstraint, create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker, Session

# Database setup
BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "auth.db"
DATABASE_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class User(Base):
    """User model for authentication."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    jira_token = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    sessions = relationship("SessionToken", back_populates="user", cascade="all, delete-orphan")


class SessionToken(Base):
    """Session token model for cookie-based authentication."""
    __tablename__ = "session_tokens"

    id = Column(Integer, primary_key=True, index=True)
    token = Column(String(255), unique=True, nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=False)

    user = relationship("User", back_populates="sessions")


class JiraTicketLink(Base):
    """Persisted Jira ticket links keyed by history session and test case."""
    __tablename__ = "jira_ticket_links"
    __table_args__ = (
        UniqueConstraint("user_id", "session_id", "case_key", "issue_key", name="uq_jira_ticket_links_user_session_case_issue"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    session_id = Column(String(255), nullable=False, index=True)
    case_key = Column(String(700), nullable=False, index=True)
    case_id = Column(String(255), nullable=True)
    case_name = Column(String(700), nullable=True)
    jira_email = Column(String(320), nullable=True)
    issue_key = Column(String(100), nullable=False)
    issue_url = Column(String(1000), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, nullable=False)


def _get_existing_columns(connection, table_name: str) -> set[str]:
    rows = connection.execute(text(f"PRAGMA table_info({table_name})")).fetchall()
    return {row[1] for row in rows}


def _ensure_sqlite_compatibility_schema():
    if engine.dialect.name != "sqlite":
        return

    with engine.begin() as connection:
        table_rows = connection.execute(
            text("SELECT name FROM sqlite_master WHERE type='table'")
        ).fetchall()
        tables = {row[0] for row in table_rows}

        if "users" in tables:
            user_columns = _get_existing_columns(connection, "users")
            if "jira_token" not in user_columns:
                connection.execute(text("ALTER TABLE users ADD COLUMN jira_token VARCHAR(500)"))
            if "created_at" not in user_columns:
                connection.execute(text("ALTER TABLE users ADD COLUMN created_at DATETIME"))
                connection.execute(
                    text("UPDATE users SET created_at = CURRENT_TIMESTAMP WHERE created_at IS NULL")
                )

        if "session_tokens" in tables:
            session_columns = _get_existing_columns(connection, "session_tokens")
            if "created_at" not in session_columns:
                connection.execute(text("ALTER TABLE session_tokens ADD COLUMN created_at DATETIME"))
                connection.execute(
                    text("UPDATE session_tokens SET created_at = CURRENT_TIMESTAMP WHERE created_at IS NULL")
                )
            if "expires_at" not in session_columns:
                connection.execute(text("ALTER TABLE session_tokens ADD COLUMN expires_at DATETIME"))

        if "jira_ticket_links" in tables:
            index_rows = connection.execute(text("PRAGMA index_list(jira_ticket_links)")).fetchall()
            has_user_scoped_unique = False
            has_old_unique = False
            has_legacy_new_unique = False

            for index_row in index_rows:
                # PRAGMA index_list: seq, name, unique, origin, partial
                index_name = str(index_row[1] or "")
                is_unique = int(index_row[2] or 0) == 1
                if not is_unique:
                    continue

                columns = connection.execute(text(f"PRAGMA index_info({index_name})")).fetchall()
                column_names = [str(col[2] or "") for col in columns]
                if column_names == ["user_id", "session_id", "case_key", "issue_key"]:
                    has_user_scoped_unique = True
                elif column_names == ["session_id", "case_key"]:
                    has_old_unique = True
                elif column_names == ["session_id", "case_key", "issue_key"]:
                    has_legacy_new_unique = True

            # SQLite does not allow dropping autoindexes backing UNIQUE constraints.
            # Rebuild the table when migrating to the latest user-scoped unique key.
            if has_old_unique or has_legacy_new_unique or not has_user_scoped_unique:
                connection.execute(text("ALTER TABLE jira_ticket_links RENAME TO jira_ticket_links_old"))
                connection.execute(
                    text(
                        "CREATE TABLE jira_ticket_links ("
                        "id INTEGER NOT NULL, "
                        "user_id INTEGER, "
                        "session_id VARCHAR(255) NOT NULL, "
                        "case_key VARCHAR(700) NOT NULL, "
                        "case_id VARCHAR(255), "
                        "case_name VARCHAR(700), "
                        "jira_email VARCHAR(320), "
                        "issue_key VARCHAR(100) NOT NULL, "
                        "issue_url VARCHAR(1000) NOT NULL, "
                        "created_at DATETIME NOT NULL, "
                        "updated_at DATETIME NOT NULL, "
                        "PRIMARY KEY (id), "
                        "CONSTRAINT uq_jira_ticket_links_user_session_case_issue "
                        "UNIQUE (user_id, session_id, case_key, issue_key), "
                        "FOREIGN KEY(user_id) REFERENCES users (id)"
                        ")"
                    )
                )
                connection.execute(
                    text(
                        "INSERT INTO jira_ticket_links "
                        "(id, user_id, session_id, case_key, case_id, case_name, jira_email, issue_key, issue_url, created_at, updated_at) "
                        "SELECT id, NULL, session_id, case_key, case_id, case_name, jira_email, issue_key, issue_url, created_at, updated_at "
                        "FROM jira_ticket_links_old"
                    )
                )
                connection.execute(text("DROP TABLE jira_ticket_links_old"))
                connection.execute(text("CREATE INDEX IF NOT EXISTS ix_jira_ticket_links_user_id ON jira_ticket_links (user_id)"))
                connection.execute(text("CREATE INDEX IF NOT EXISTS ix_jira_ticket_links_session_id ON jira_ticket_links (session_id)"))
                connection.execute(text("CREATE INDEX IF NOT EXISTS ix_jira_ticket_links_case_key ON jira_ticket_links (case_key)"))
                connection.execute(text("CREATE INDEX IF NOT EXISTS ix_jira_ticket_links_id ON jira_ticket_links (id)"))

            ticket_columns = _get_existing_columns(connection, "jira_ticket_links")
            if "user_id" not in ticket_columns:
                connection.execute(text("ALTER TABLE jira_ticket_links ADD COLUMN user_id INTEGER"))
                connection.execute(text("CREATE INDEX IF NOT EXISTS ix_jira_ticket_links_user_id ON jira_ticket_links (user_id)"))
            if "jira_email" not in ticket_columns:
                connection.execute(text("ALTER TABLE jira_ticket_links ADD COLUMN jira_email VARCHAR(320)"))


def init_db():
    """Initialize the database tables."""
    Base.metadata.create_all(bind=engine)
    _ensure_sqlite_compatibility_schema()


def get_db() -> Session:
    """Get database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
