from psycopg.errors import UniqueViolation
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import DuplicateEmailError
from app.models.user import User


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        name: str,
        email: str,
        password_hash: str,
        role: str = "customer",
    ) -> User:
        user = User(
            name=name,
            email=email,
            password_hash=password_hash,
            role=role,
        )

        self.db.add(user)

        try:
            self.db.commit()

        except IntegrityError as exc:
            self.db.rollback()

            if (
                isinstance(exc.orig, UniqueViolation)
                and exc.orig.diag.constraint_name == "users_email_key"
            ):
                raise DuplicateEmailError(
                    "Email already registered"
                ) from exc

            raise

        self.db.refresh(user)
        return user

    def get_by_email(self, email: str) -> User | None:
        statement = select(User).where(User.email == email)
        return self.db.execute(statement).scalar_one_or_none()

    def get_by_id(self, user_id: int) -> User | None:
        return self.db.get(User, user_id)