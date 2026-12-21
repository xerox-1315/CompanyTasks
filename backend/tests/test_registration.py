from uuid import uuid4

from argon2 import PasswordHasher
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User


def test_register_creates_user_with_hashed_password_and_default_role(database_client):
    client, connection = database_client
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


def test_register_rejects_duplicate_login(database_client):
    client, _ = database_client
    data = {"login": f"test-{uuid4().hex[:12]}", "password": "TestPass1!"}

    assert client.post("/api/register", json=data).status_code == 201
    response = client.post("/api/register", json=data)

    assert response.status_code == 409
    assert response.json() == {"detail": "Этот логин уже занят."}


def test_register_rejects_weak_password_without_echoing_it(database_client):
    client, _ = database_client
    password = "weak-password"

    response = client.post("/api/register", json={"login": "test-user", "password": password})

    assert response.status_code == 422
    assert "Пароль должен содержать" in response.json()["detail"]
    assert password not in response.text
