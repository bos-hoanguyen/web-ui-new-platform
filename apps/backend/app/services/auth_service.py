import secrets
from datetime import datetime, timedelta

from passlib.context import CryptContext
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.repositories.auth_repository import AuthRepository
from app.repositories.database import User

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthService:
    def __init__(self, repository: AuthRepository):
        self.repository = repository

    def register_user(self, username: str, password: str, jira_token: str = "") -> User:
        hashed_password = pwd_context.hash(password)
        try:
            return self.repository.create_user(username, hashed_password, jira_token)
        except IntegrityError as exc:
            raise ValueError("Username already exists") from exc

    def authenticate_user(self, username: str, password: str) -> User | None:
        user = self.repository.get_user_by_username(username)
        if not user:
            return None
        if not pwd_context.verify(password, user.hashed_password):
            return None
        return user

    def create_session(self, user_id: int) -> str:
        token = secrets.token_urlsafe(32)
        expires_at = datetime.utcnow() + timedelta(hours=settings.session_expire_hours)
        self.repository.create_session(token, user_id, expires_at)
        return token

    def user_from_session(self, token: str | None) -> User | None:
        if not token:
            return None
        session = self.repository.get_session(token)
        if not session:
            return None
        if session.expires_at < datetime.utcnow():
            self.repository.delete_session(token)
            return None
        return session.user

    def delete_session(self, token: str | None) -> None:
        if token:
            self.repository.delete_session(token)

    def update_jira_token(self, user_id: int, jira_token: str) -> bool:
        return self.repository.update_jira_token(user_id, jira_token)
