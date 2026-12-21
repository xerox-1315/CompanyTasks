import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database import get_session
from app.main import app


@pytest.fixture
def database_client(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "company-tasks-integration-tests-only")
    engine = create_engine(os.environ["TEST_DATABASE_URL"], hide_parameters=True)
    with engine.connect() as connection:
        transaction = connection.begin()

        def test_session():
            with Session(bind=connection, join_transaction_mode="create_savepoint") as session:
                yield session

        app.dependency_overrides[get_session] = test_session
        try:
            with TestClient(app) as client:
                yield client, connection
        finally:
            app.dependency_overrides.pop(get_session)
            transaction.rollback()
    engine.dispose()
