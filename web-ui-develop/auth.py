"""Authentication and session management."""

import secrets
from datetime import datetime, timedelta
from typing import Optional

from passlib.context import CryptContext
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from database import User, SessionToken

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Session settings
SESSION_COOKIE_NAME = "session_token"
SESSION_EXPIRE_HOURS = 24 * 7  # 7 days


def hash_password(password: str) -> str:
    """Hash a password for secure storage."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain password against a hashed password."""
    return pwd_context.verify(plain_password, hashed_password)


def create_session_token() -> str:
    """Generate a secure random session token."""
    return secrets.token_urlsafe(32)


def create_user(db: Session, username: str, password: str, jira_token: str = "") -> User:
    """Create a new user with hashed password."""
    hashed_password = hash_password(password)
    user = User(
        username=username,
        hashed_password=hashed_password,
        jira_token=jira_token,
        created_at=datetime.utcnow(),
    )
    db.add(user)
    try:
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise
    except SQLAlchemyError:
        db.rollback()
        raise
    return user


def authenticate_user(db: Session, username: str, password: str) -> Optional[User]:
    """Authenticate a user by username and password."""
    user = db.query(User).filter(User.username == username).first()
    if not user or not verify_password(password, user.hashed_password):
        return None
    return user


def create_session(db: Session, user_id: int) -> str:
    """Create a new session for a user and return the token."""
    token = create_session_token()
    expires_at = datetime.utcnow() + timedelta(hours=SESSION_EXPIRE_HOURS)
    
    session = SessionToken(
        token=token,
        user_id=user_id,
        created_at=datetime.utcnow(),
        expires_at=expires_at,
    )
    db.add(session)
    db.commit()
    return token


def get_user_from_session(db: Session, token: str) -> Optional[User]:
    """Get user from session token if valid."""
    session = db.query(SessionToken).filter(SessionToken.token == token).first()
    if not session:
        return None
    
    # Check if session is expired
    if session.expires_at < datetime.utcnow():
        db.delete(session)
        db.commit()
        return None
    
    return session.user


def delete_session(db: Session, token: str) -> bool:
    """Delete a session token (logout)."""
    session = db.query(SessionToken).filter(SessionToken.token == token).first()
    if session:
        db.delete(session)
        db.commit()
        return True
    return False


def update_jira_token(db: Session, user_id: int, jira_token: str) -> bool:
    """Update user's Jira token."""
    user = db.query(User).filter(User.id == user_id).first()
    if user:
        user.jira_token = jira_token
        db.commit()
        return True
    return False
