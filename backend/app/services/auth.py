from app.core.exceptions import InvalidCredentialsError
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
)
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.user import UserRegister, UserLogin


class AuthService:
    def __init__(self, user_repository: UserRepository):
        self.user_repository = user_repository

    def register(self, data: UserRegister) -> User:
        hashed_password = hash_password(data.password)

        return self.user_repository.create(
            name=data.name,
            email=data.email,
            password_hash=hashed_password,
        )

    def login(self, data: UserLogin) -> str:
        user = self.user_repository.get_by_email(data.email)

        if user is None:
            raise InvalidCredentialsError(
                "Invalid email or password"
            )

        if not verify_password(
            data.password,
            user.password_hash,
        ):
            raise InvalidCredentialsError(
                "Invalid email or password"
            )

        return create_access_token(user.id)