from sqlalchemy import select

from app.core.security import verify_password
from app.models.user import User
import pytest

from app.repositories.user import UserRepository
from app.schemas.user import UserRegister
from app.services.admin import AdminService

def test_admin_cli_creates_admin(db_session, monkeypatch, capsys):
    from app.cli import create_admin

    inputs = iter([
        "System Admin",
        "admin@example.com",
    ])

    monkeypatch.setattr(
        "builtins.input",
        lambda prompt: next(inputs),
    )

    monkeypatch.setattr(
        create_admin,
        "getpass",
        lambda prompt: "Secure@123",
    )

    result = create_admin.main(db=db_session)

    assert result == 0

    saved_admin = db_session.execute(
        select(User).where(User.email == "admin@example.com")
    ).scalar_one()

    assert saved_admin.name == "System Admin"
    assert saved_admin.role == "admin"

    assert verify_password(
        "Secure@123",
        saved_admin.password_hash,
    )

    output = capsys.readouterr().out

    assert "Admin account created successfully" in output
    assert "Secure@123" not in output
    assert saved_admin.password_hash not in output
def test_admin_cli_rejects_password_mismatch(
    db_session, monkeypatch, capsys
):
    from app.cli import create_admin

    inputs = iter(["System Admin", "admin@example.com"])
    passwords = iter(["Secure@123", "Different@123"])

    monkeypatch.setattr(
        "builtins.input",
        lambda prompt: next(inputs),
    )
    monkeypatch.setattr(
        create_admin,
        "getpass",
        lambda prompt: next(passwords),
    )

    result = create_admin.main(db=db_session)

    assert result == 1

    output = capsys.readouterr().out
    assert "Passwords do not match" in output
    assert "Secure@123" not in output

    from sqlalchemy import select
    assert db_session.execute(
        select(User).where(User.email == "admin@example.com")
    ).scalar_one_or_none() is None


def test_admin_cli_rejects_invalid_details(
    db_session, monkeypatch, capsys
):
    from app.cli import create_admin

    inputs = iter(["System Admin", "invalid-email"])

    monkeypatch.setattr(
        "builtins.input",
        lambda prompt: next(inputs),
    )
    monkeypatch.setattr(
        create_admin,
        "getpass",
        lambda prompt: "Secure@123",
    )

    result = create_admin.main(db=db_session)

    assert result == 1
    assert "Invalid admin details" in capsys.readouterr().out


def test_admin_cli_rejects_duplicate_email(
    db_session, monkeypatch, capsys
):
    from app.cli import create_admin

    service = AdminService(UserRepository(db_session))

    service.create_admin(
        UserRegister(
            name="Existing Admin",
            email="admin@example.com",
            password="Secure@123",
        )
    )

    inputs = iter(["New Admin", "admin@example.com"])

    monkeypatch.setattr(
        "builtins.input",
        lambda prompt: next(inputs),
    )
    monkeypatch.setattr(
        create_admin,
        "getpass",
        lambda prompt: "Secure@123",
    )

    result = create_admin.main(db=db_session)

    assert result == 1
    assert "Email already registered" in capsys.readouterr().out