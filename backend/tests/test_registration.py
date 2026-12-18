import os
from uuid import uuid4

import pytest
from argon2 import PasswordHasher
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.database import get_session
from app.main import app
from app.models import User


@pytest.fixture
def registration():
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


def test_register_creates_user_with_hashed_password_and_default_role(registration):
    client, connection = registration
    login = f"test-{uuid4().hex[:12]}"
    password = "TestPass1!"

    response = client.post("/api/register", json={"login": login, "password": password})

    assert response.status_code == 201
    assert response.json() == {"message": "Учётная запись создана."}
    with Session(bind=connection) as session:
        user = session.scalars(select(User).where(User.login == login)).one()
        assert user.password_hash.startswith("$argon2id$")
        assert PasswordHasher().verify(user.password_hash, password)
        assert [role.name for role in user.roles] == ["user"]


def test_register_rejects_duplicate_login(registration):
    client, _ = registration
    data = {"login": f"test-{uuid4().hex[:12]}", "password": "TestPass1!"}

    assert client.post("/api/register", json=data).status_code == 201
    response = client.post("/api/register", json=data)

    assert response.status_code == 409
    assert response.json() == {"detail": "Этот логин уже занят."}


def test_register_rejects_weak_password_without_echoing_it(registration):
    client, _ = registration
    password = "weak-password"

    response = client.post("/api/register", json={"login": "test-user", "password": password})

    assert response.status_code == 422
    assert "Пароль должен содержать" in response.json()["detail"]
    assert password not in response.text
