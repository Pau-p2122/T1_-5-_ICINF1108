from datetime import datetime

from sqlalchemy.orm import Session

from app.infrastructure.models.orm_models import UserModel


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, user_id: int):
        return self.db.query(UserModel).filter(UserModel.id == user_id).first()

    def get_by_email(self, email: str):
        return (
            self.db.query(UserModel)
            .filter(UserModel.email == email.lower())
            .first()
        )

    def create(self, email: str, password_hash: str, role: str = "collector"):
        user = UserModel(
            email=email.lower(),
            password_hash=password_hash,
            role=role,
            balance=0.0,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def register_failed_login(self, user, max_attempts: int, lock_until: datetime):
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= max_attempts:
            user.locked_until = lock_until
        self.db.commit()
        self.db.refresh(user)
        return user

    def reset_login_attempts(self, user):
        user.failed_login_attempts = 0
        user.locked_until = None
        self.db.commit()

    def update_password_hash(self, user, password_hash: str):
        user.password_hash = password_hash
        self.db.commit()
        self.db.refresh(user)
        return user