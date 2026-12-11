from sqlalchemy import select

from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.user import UserRegister


def test_create_admin_account(db_session):
    from app.services.admin import AdminService

    repository = UserRepository(db_session)
    service = AdminService(repository)

    data = UserRegister(
        name="System Admin",
        email="admin@example.com",
        password="Secure@123",
    )

    admin = service.create_admin(data)

    assert admin.id is not None
    assert admin.name == "System Admin"
    assert admin.email == "admin@example.com"
    assert admin.role == "admin"

    statement = select(User).where(
        User.email == "admin@example.com"
    )

    saved_user = db_session.execute(
        statement
    ).scalar_one()

    assert saved_user.id == admin.id
    assert saved_user.role == "admin"