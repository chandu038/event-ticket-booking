from sqlalchemy import select

from app.core.security import verify_password
from app.models.user import User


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