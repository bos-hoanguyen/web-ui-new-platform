from datetime import datetime

from sqlalchemy.orm import Session

from app.repositories.database import SessionToken, User


class AuthRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_user_by_username(self, username: str) -> User | None:
        return self.db.query(User).filter(User.username == username).first()

    def get_user_by_id(self, user_id: int) -> User | None:
        return self.db.query(User).filter(User.id == user_id).first()

    def create_user(self, username: str, hashed_password: str, jira_token: str = "") -> User:
        user = User(
            username=username,
            hashed_password=hashed_password,
            jira_token=jira_token,
            created_at=datetime.utcnow(),
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def create_session(self, token: str, user_id: int, expires_at: datetime) -> SessionToken:
        session = SessionToken(
            token=token,
            user_id=user_id,
            created_at=datetime.utcnow(),
            expires_at=expires_at,
        )
        self.db.add(session)
        self.db.commit()
        return session

    def get_session(self, token: str) -> SessionToken | None:
        return self.db.query(SessionToken).filter(SessionToken.token == token).first()

    def delete_session(self, token: str) -> None:
        session = self.get_session(token)
        if session:
            self.db.delete(session)
            self.db.commit()

    def update_jira_token(self, user_id: int, jira_token: str) -> bool:
        user = self.get_user_by_id(user_id)
        if not user:
            return False
        user.jira_token = jira_token
        self.db.commit()
        return True
