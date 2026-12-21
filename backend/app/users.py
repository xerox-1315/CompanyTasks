from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.auth import CurrentUser, Database, permissions_for, require_permission
from app.models import Role, User, user_roles

router = APIRouter(prefix="/api/users")
RoleName = Literal["user", "moderator", "admin"]


class UserSummary(BaseModel):
    id: int
    login: str
    roles: list[str]


class RolesInput(BaseModel):
    roles: set[RoleName] = Field(min_length=1)


@router.get("")
def list_users(session: Database, user: CurrentUser) -> list[UserSummary]:
    permissions = permissions_for(user)
    can_manage = "roles:manage" in permissions
    if not can_manage and "tasks:create" not in permissions:
        raise HTTPException(403, "У вас нет доступа к списку сотрудников.")
    query = select(User).order_by(User.login)
    if can_manage:
        query = query.options(selectinload(User.roles))
    return [
        UserSummary(
            id=employee.id,
            login=employee.login,
            roles=sorted(role.name for role in employee.roles) if can_manage else [],
        )
        for employee in session.scalars(query)
    ]

@router.put("/{user_id}/roles")
def assign_roles(
    user_id: int, data: RolesInput, session: Database, user: CurrentUser
) -> UserSummary:
    require_permission(user, "roles:manage")
    admin = session.scalar(select(Role).where(Role.name == "admin").with_for_update())
    session.expire(user, ["roles"])
    require_permission(user, "roles:manage")
    employee = session.get(User, user_id)
    if employee is None:
        raise HTTPException(404, "Сотрудник не найден.")
    if admin and "admin" not in data.roles and admin in employee.roles:
        admin_count = session.scalar(
            select(func.count()).select_from(user_roles).where(user_roles.c.role_id == admin.id)
        )
        if admin_count == 1:
            raise HTTPException(409, "Нельзя снять роль у последнего администратора.")

    roles = list(session.scalars(select(Role).where(Role.name.in_(data.roles))))
    if len(roles) != len(data.roles):
        raise HTTPException(500, "Роли ещё не настроены.")
    employee.roles = roles
    session.commit()
    return UserSummary(id=employee.id, login=employee.login, roles=sorted(data.roles))