import os
from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, SecretStr
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import User
from app.registration import hasher

router = APIRouter(prefix="/api")
Database = Annotated[Session, Depends(get_session)]
bearer = HTTPBearer(auto_error=False)


class LoginRequest(BaseModel):
    login: str = Field(min_length=1, max_length=32)
    password: SecretStr


class Account(BaseModel):
    id: int
    login: str
    roles: list[str]
    permissions: list[str]


def signing_key() -> str:
    key = os.getenv("SECRET_KEY", "")
    if len(key.encode()) < 32:
        raise HTTPException(503, "Вход временно недоступен.")
    return key


def unauthorized(message: str = "Войдите в аккаунт.") -> HTTPException:
    return HTTPException(401, message, headers={"WWW-Authenticate": "Bearer"})


def current_user(
    session: Database,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User:
    if credentials is None:
        raise unauthorized()
    try:
        payload = jwt.decode(
            credentials.credentials, signing_key(), algorithms=["HS256"],
            options={"require": ["sub", "exp", "iat"]},
        )
        user_id = int(payload["sub"])
    except (jwt.InvalidTokenError, ValueError):
        raise unauthorized("Срок входа истёк. Войдите снова.") from None

    user = session.get(User, user_id)
    if user is None:
        raise unauthorized()
    return user


CurrentUser = Annotated[User, Depends(current_user)]


def permissions_for(user: User) -> set[str]:
    return {permission.code for role in user.roles for permission in role.permissions}


def require_permission(user: User, permission: str) -> None:
    if permission not in permissions_for(user):
        raise HTTPException(403, "У вас нет права на это действие.")


@router.post("/login")
def login(data: LoginRequest, session: Database) -> dict[str, str]:
    key = signing_key()
    user = session.scalar(select(User).where(User.login == data.login))
    if user is None:
        raise unauthorized("Неверный логин или пароль.")
    try:
        hasher.verify(user.password_hash, data.password.get_secret_value())
    except (InvalidHashError, VerificationError, UnicodeError):
        raise unauthorized("Неверный логин или пароль.") from None

    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {"sub": str(user.id), "iat": now, "exp": now + timedelta(hours=1)},
        key,
        algorithm="HS256",
    )
    return {"access_token": token, "token_type": "bearer"}


@router.get("/me")
def me(user: CurrentUser) -> Account:
    return Account(
        id=user.id,
        login=user.login,
        roles=sorted(role.name for role in user.roles),
        permissions=sorted(permissions_for(user)),
    )
