import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Role, User
from app.registration import hasher

PASSWORD = "TestPass1!"


@pytest.fixture
def accounts(database_client):
    client, connection = database_client
    with Session(bind=connection, join_transaction_mode="create_savepoint") as session:
        role_map = {role.name: role for role in session.scalars(select(Role))}
        users = [
            User(login=login, password_hash=hasher.hash(PASSWORD), roles=[role_map[role]])
            for login, role in (
                ("test_employee", "user"),
                ("test_other_employee", "user"),
                ("test_moderator", "moderator"),
                ("test_admin", "admin"),
            )
        ]
        session.add_all(users)
        session.flush()
        ids = {user.login: user.id for user in users}
        session.commit()

    headers = {}
    for login in ids:
        response = client.post("/api/login", json={"login": login, "password": PASSWORD})
        assert response.status_code == 200
        headers[login] = {"Authorization": f"Bearer {response.json()['access_token']}"}
    return client, ids, headers


def test_employee_sees_assigned_tasks_and_moderator_can_edit(accounts):
    client, ids, headers = accounts
    moderator = headers["test_moderator"]
    employee = headers["test_employee"]
    data = {"title": "Подготовить отчёт", "assignee_id": ids["test_employee"]}
    created = client.post("/api/tasks", headers=moderator, json=data)
    assert created.status_code == 201
    task_id = created.json()["id"]
    edited = client.put(
        f"/api/tasks/{task_id}", headers=moderator, json={**data, "status": "in_progress"}
    )
    assert edited.status_code == 200
    assert edited.json()["status"] == "in_progress"

    assigned = client.get("/api/tasks", headers=employee).json()
    assert [task["id"] for task in assigned] == [task_id]
    assert client.get("/api/tasks", headers=headers["test_other_employee"]).json() == []
    assert client.get("/api/tasks").status_code == 401
    assert client.post("/api/tasks", headers=employee, json=data).status_code == 403
    assert client.put(f"/api/tasks/{task_id}", headers=employee, json=data).status_code == 403
    assert client.delete(f"/api/tasks/{task_id}", headers=moderator).status_code == 403
    assert client.delete(f"/api/tasks/{task_id}", headers=headers["test_admin"]).status_code == 204


def test_only_admin_changes_roles_and_existing_token_uses_new_roles(accounts):
    client, ids, headers = accounts
    target = f"/api/users/{ids['test_employee']}/roles"
    employee = headers["test_employee"]
    admin = headers["test_admin"]
    roles = {"roles": ["user", "moderator"]}
    assert client.put(target, headers=headers["test_moderator"], json=roles).status_code == 403
    response = client.put(target, headers=admin, json=roles)
    assert response.status_code == 200
    assert response.json()["roles"] == ["moderator", "user"]
    assert "tasks:create" in client.get("/api/me", headers=employee).json()["permissions"]

    assert client.put(target, headers=admin, json={"roles": ["user"]}).status_code == 200
    assert "tasks:create" not in client.get("/api/me", headers=employee).json()["permissions"]
    assert client.post(
        "/api/login", json={"login": "test_employee", "password": "Wrong1!"}
    ).status_code == 401
