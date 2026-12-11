from sqlalchemy import select

from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.user import UserRegister
from app.core.security import verify_password
import pytest
from pydantic import ValidationError
import pytest
from app.core.exceptions import DuplicateEmailError
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.api.dependencies import require_admin
from app.db.session import get_db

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
def test_duplicate_admin_email_is_rejected(db_session):
    from app.services.admin import AdminService

    repository = UserRepository(db_session)
    service = AdminService(repository)

    admin_data = UserRegister(
        name="System Admin",
        email="admin@example.com",
        password="Secure@123",
    )

    # First admin creation must succeed
    first_admin = service.create_admin(admin_data)

    assert first_admin.id is not None
    assert first_admin.role == "admin"

    # Creating another admin with the same email must fail
    with pytest.raises(
        DuplicateEmailError,
        match="Email already registered",
    ):
        service.create_admin(admin_data)

    # Verify the original admin still exists
    db_session.expire_all()

    saved_admin = db_session.get(User, first_admin.id)

    assert saved_admin is not None
    assert saved_admin.role == "admin"
    assert saved_admin.email == "admin@example.com"
@pytest.mark.parametrize(
    "field, invalid_value",
    [
        ("name", ""),
        ("email", "invalid-email"),
        ("password", "weak"),
        ("password", "password123"),
        ("password", "PASSWORD@123"),
        ("password", "Password123"),
    ],
)
def test_invalid_admin_details_are_rejected(
    field, invalid_value
):
    data = {
        "name": "System Admin",
        "email": "admin@example.com",
        "password": "Secure@123",
    }

    data[field] = invalid_value

    with pytest.raises(ValidationError) as exc:
        UserRegister(**data)

    assert any(
        error["loc"] == (field,)
        for error in exc.value.errors()
    )
def test_admin_can_login_and_access_admin_endpoint(
    client, db_session
):
    from app.services.admin import AdminService

    service = AdminService(UserRepository(db_session))

    admin = service.create_admin(
        UserRegister(
            name="System Admin",
            email="admin@example.com",
            password="Secure@123",
        )
    )

    # Step 1: Login using normal authentication API
    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "admin@example.com",
            "password": "Secure@123",
        },
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    assert token

    # Step 2: Verify authenticated admin profile
    profile_response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert profile_response.status_code == 200
    assert profile_response.json()["id"] == admin.id
    assert profile_response.json()["role"] == "admin"

    # Step 3: Verify admin-only endpoint access
    test_app = FastAPI()

    def override_get_db():
        yield db_session

    test_app.dependency_overrides[get_db] = override_get_db

    @test_app.get("/admin-only")
    def admin_endpoint(
        current_user: User = Depends(require_admin),
    ):
        return {
            "message": "Admin access granted",
            "role": current_user.role,
        }

    with TestClient(test_app) as admin_client:
        response = admin_client.get(
            "/admin-only",
            headers={"Authorization": f"Bearer {token}"},
        )

    assert response.status_code == 200
    assert response.json() == {
        "message": "Admin access granted",
        "role": "admin",
    }