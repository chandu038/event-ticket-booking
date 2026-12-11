from getpass import getpass

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.exceptions import DuplicateEmailError
from app.db.session import SessionLocal
from app.repositories.user import UserRepository
from app.schemas.user import UserRegister
from app.services.admin import AdminService


def main(db: Session | None = None) -> int:
    owns_session = db is None
    session = db if db is not None else SessionLocal()

    try:
        name = input("Admin name: ").strip()
        email = input("Admin email: ").strip()

        password = getpass("Password: ")
        confirm_password = getpass("Confirm password: ")

        if password != confirm_password:
            print("Error: Passwords do not match")
            return 1

        try:
            data = UserRegister(
                name=name,
                email=email,
                password=password,
            )
        except ValidationError:
            print(
                "Error: Invalid admin details. "
                "Check the name, email and password requirements."
            )
            return 1

        service = AdminService(UserRepository(session))

        try:
            service.create_admin(data)
        except DuplicateEmailError:
            print("Error: Email already registered")
            return 1

        print("Admin account created successfully")
        return 0

    finally:
        if owns_session:
            session.close()


if __name__ == "__main__":
    raise SystemExit(main())