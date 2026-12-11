from app.core.security import hash_password
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.user import UserRegister


class AdminService:
    def __init__(self, user_repository: UserRepository):
        self.user_repository = user_repository

    def create_admin(self, data: UserRegister) -> User:
        hashed_password = hash_password(data.password)

        return self.user_repository.create(
            name=data.name,
            email=data.email,
            password_hash=hashed_password,
            role="admin",
        )