from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.db.session import get_db
from app.models.user import User
from app.core.security import create_access_token
import jwt

from app.core.config import settings


def test_admin_can_access_admin_only_endpoint(
    client, db_session
):
    from app.api.dependencies import require_admin

    registration_response = client.post(
        "/api/auth/register",
        json={
            "name": "Admin User",
            "email": "admin@example.com",
            "password": "Secure@123",
        },
    )

    assert registration_response.status_code == 201

    user_id = registration_response.json()["id"]

    user = db_session.get(User, user_id)

    assert user is not None

    user.role = "admin"
    db_session.commit()

    token = create_access_token(user_id)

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
            headers={
                "Authorization": f"Bearer {token}"
            },
        )

    assert response.status_code == 200

    assert response.json() == {
        "message": "Admin access granted",
        "role": "admin",
    }
def test_customer_cannot_access_admin_only_endpoint(
    client, db_session
):
    from app.api.dependencies import require_admin

    registration_response = client.post(
        "/api/auth/register",
        json={
            "name": "Customer User",
            "email": "customer@example.com",
            "password": "Secure@123",
        },
    )

    assert registration_response.status_code == 201

    registered_user = registration_response.json()

    assert registered_user["role"] == "customer"

    token = create_access_token(registered_user["id"])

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
            headers={
                "Authorization": f"Bearer {token}"
            },
        )

    assert response.status_code == 403

    assert response.json() == {
        "detail": "Admin access required"
    }
def test_unauthenticated_user_cannot_access_admin_only_endpoint(
    db_session,
):
    from app.api.dependencies import require_admin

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
        response = admin_client.get("/admin-only")

    assert response.status_code == 401

    assert response.json() == {
        "detail": "Invalid or missing authentication credentials"
    }

    assert response.headers["WWW-Authenticate"] == "Bearer"
def test_customer_with_admin_jwt_claim_cannot_access_admin_endpoint(
    client, db_session
):
    from app.api.dependencies import require_admin

    registration_response = client.post(
        "/api/auth/register",
        json={
            "name": "Customer User",
            "email": "customer@example.com",
            "password": "Secure@123",
        },
    )

    assert registration_response.status_code == 201

    registered_user = registration_response.json()

    assert registered_user["role"] == "customer"

    token = create_access_token(registered_user["id"])

    payload = jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
    )

    payload["role"] = "admin"

    misleading_token = jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )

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
            headers={
                "Authorization": f"Bearer {misleading_token}"
            },
        )

    assert response.status_code == 403

    assert response.json() == {
        "detail": "Admin access required"
    }
def test_admin_loses_access_after_role_revocation(
    client, db_session
):
    from app.api.dependencies import require_admin

    registration_response = client.post(
        "/api/auth/register",
        json={
            "name": "Admin User",
            "email": "admin@example.com",
            "password": "Secure@123",
        },
    )

    assert registration_response.status_code == 201

    user_id = registration_response.json()["id"]

    user = db_session.get(User, user_id)

    assert user is not None

    user.role = "admin"
    db_session.commit()

    token = create_access_token(user_id)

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

    headers = {
        "Authorization": f"Bearer {token}"
    }

    with TestClient(test_app) as admin_client:

        # Verify initial admin access
        response = admin_client.get(
            "/admin-only",
            headers=headers,
        )

        assert response.status_code == 200
        assert response.json()["role"] == "admin"

        # Revoke admin permissions
        user.role = "customer"
        db_session.commit()
        db_session.expire_all()

        # Retry using the same JWT
        response = admin_client.get(
            "/admin-only",
            headers=headers,
        )

        assert response.status_code == 403

        assert response.json() == {
            "detail": "Admin access required"
        }