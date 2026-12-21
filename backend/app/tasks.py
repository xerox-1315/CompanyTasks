from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.auth import CurrentUser, Database, require_permission
from app.models import Task, User

router = APIRouter(prefix="/api/tasks")
TaskStatus = Literal["new", "in_progress", "done"]


class TaskInput(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    description: str | None = None
    status: TaskStatus = "new"
    assignee_id: int = Field(gt=0)


class TaskView(TaskInput):
    id: int
    created_by_id: int
    created_at: datetime
    updated_at: datetime
    assignee_login: str


def task_view(task: Task) -> TaskView:
    return TaskView(
        id=task.id,
        title=task.title,
        description=task.description,
        status=task.status,
        assignee_id=task.assignee_id,
        assignee_login=task.assignee.login,
        created_by_id=task.created_by_id,
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


def get_task(task_id: int, session: Database) -> Task:
    task = session.get(Task, task_id)
    if task is None:
        raise HTTPException(404, "Задача не найдена.")
    return task


def update_fields(task: Task, data: TaskInput, session: Database) -> None:
    assignee = session.get(User, data.assignee_id)
    if assignee is None:
        raise HTTPException(422, "Выберите существующего сотрудника.")
    task.title = data.title
    task.description = data.description
    task.status = data.status
    task.assignee = assignee


@router.get("")
def list_tasks(session: Database, user: CurrentUser) -> list[TaskView]:
    require_permission(user, "tasks:read")
    query = select(Task).options(selectinload(Task.assignee)).order_by(Task.id.desc())
    if not any(role.name in {"moderator", "admin"} for role in user.roles):
        query = query.where(Task.assignee_id == user.id)
    return [task_view(task) for task in session.scalars(query)]


@router.post("", status_code=201)
def create_task(data: TaskInput, session: Database, user: CurrentUser) -> TaskView:
    require_permission(user, "tasks:create")
    task = Task(created_by_id=user.id)
    update_fields(task, data, session)
    session.add(task)
    session.commit()
    return task_view(task)


@router.put("/{task_id}")
def edit_task(task_id: int, data: TaskInput, session: Database, user: CurrentUser) -> TaskView:
    require_permission(user, "tasks:update")
    task = get_task(task_id, session)
    update_fields(task, data, session)
    session.commit()
    return task_view(task)


@router.delete("/{task_id}", status_code=204)
def delete_task(task_id: int, session: Database, user: CurrentUser) -> Response:
    require_permission(user, "tasks:delete")
    session.delete(get_task(task_id, session))
    session.commit()
    return Response(status_code=204)
