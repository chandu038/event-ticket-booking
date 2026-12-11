from sqlalchemy import select

from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.user import UserRegister
from app.core.security import verify_password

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
def test_admin_password_is_securely_hashed(db_session):
    from app.services.admin import AdminService

    repository = UserRepository(db_session)
    service = AdminService(repository)

    plaintext_password = "Secure@123"

    admin = service.create_admin(
        UserRegister(
            name="Secure Admin",
            email="secureadmin@example.com",
            password=plaintext_password,
        )
    )

    db_session.expire_all()

    saved_admin = db_session.get(User, admin.id)

    assert saved_admin is not None
    assert saved_admin.role == "admin"

    # Password must never be stored as plaintext
    assert saved_admin.password_hash != plaintext_password

    # Verify Argon2id hashing
    assert saved_admin.password_hash.startswith("$argon2id$")

    # Correct password must work
    assert verify_password(
        plaintext_password,
        saved_admin.password_hash,
    )

    # Incorrect password must fail
    assert not verify_password(
        "Wrong@123",
        saved_admin.password_hash,
    )