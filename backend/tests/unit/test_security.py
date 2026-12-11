import jwt
import pytest

from app.core.config import settings
from app.core.security import create_access_token


def test_expired_access_token_is_rejected(monkeypatch):
    monkeypatch.setattr(
        settings,
        "jwt_access_token_expire_minutes",
        -1,
    )

    token = create_access_token(user_id=1)

    with pytest.raises(jwt.ExpiredSignatureError):
        jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            options={
                "require": ["sub", "iat", "exp"]
            },
        )