from sqlalchemy import text
from app.main import app
from app.db.session import get_db

def test_database_session_uses_test_database(db_session):
    database_name = db_session.execute(
        text("SELECT current_database()")
    ).scalar_one()

    assert database_name == "event_booking_test"


def test_database_session_can_execute_queries(db_session):
    result = db_session.execute(
        text("SELECT 1")
    ).scalar_one()

    assert result == 1
def test_database_changes_are_rolled_back(test_engine, db_session):
    db_session.execute(
        text("CREATE TABLE fixture_probe (id INTEGER)")
    )
    db_session.commit()

    assert db_session.execute(
        text("SELECT to_regclass('fixture_probe')")
    ).scalar_one() is not None

    with test_engine.connect() as connection:
        assert connection.execute(
            text("SELECT to_regclass('fixture_probe')")
        ).scalar_one() is None

def test_api_client_uses_test_database(client, db_session):
    override = app.dependency_overrides[get_db]
    session_generator = override()

    try:
        session = next(session_generator)

        assert session is db_session
        assert session.execute(
            text("SELECT current_database()")
        ).scalar_one() == "event_booking_test"
    finally:
        session_generator.close()