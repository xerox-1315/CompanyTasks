import logging
import os

from argon2 import PasswordHasher, Type
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, SecretStr, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import Role, User

router = APIRouter()
logger = logging.getLogger("uvicorn.error")
hasher = PasswordHasher(
    time_cost=int(os.getenv("ARGON2_TIME_COST", "3")),
    memory_cost=int(os.getenv("ARGON2_MEMORY_COST", "65536")),
    parallelism=int(os.getenv("ARGON2_PARALLELISM", "4")),
    type=Type.ID,
)

LOGIN_ERROR = "Логин должен содержать от 3 до 32 латинских букв, цифр или символов . _ -"
PASSWORD_ERROR = (
    "Пароль должен содержать минимум 8 символов, заглавную и строчную буквы, "
    "цифру и специальный символ."
)


class RegisterRequest(BaseModel):
    login: str = Field(min_length=3, max_length=32, pattern=r"^[a-zA-Z0-9._-]+$")
    password: SecretStr

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: SecretStr) -> SecretStr:
        password = value.get_secret_value()
        if not (
            len(password) >= 8
            and any(char.isupper() for char in password)
            and any(char.islower() for char in password)
            and any(char.isdigit() for char in password)
            and any(not char.isalnum() and not char.isspace() for char in password)
        ):
            raise ValueError(PASSWORD_ERROR)
        return value


async def validation_error(request: Request, error: RequestValidationError) -> JSONResponse:
    logger.info('{"event":"request_validation_failed"}')
    if request.url.path == "/api/register":
        field_messages = {"login": LOGIN_ERROR, "password": PASSWORD_ERROR}
        for issue in error.errors():
            location = issue["loc"]
            if location and location[-1] in field_messages:
                return JSONResponse(status_code=422, content={"detail": field_messages[location[-1]]})
    return JSONResponse(status_code=422, content={"detail": "Проверьте данные запроса."})


@router.post("/api/register", status_code=201)
def register(data: RegisterRequest, session: Session = Depends(get_session)) -> dict[str, str]:
    try:
        role = session.scalar(select(Role).where(Role.name == "user"))
        if role is None:
            logger.error('{"event":"registration_role_missing"}')
            raise HTTPException(500, "Регистрация временно недоступна.")

        user = User(
            login=data.login,
            password_hash=hasher.hash(data.password.get_secret_value()),
            roles=[role],
        )
        session.add(user)
        session.commit()
    except SQLAlchemyError as error:
        session.rollback()
        if isinstance(error, IntegrityError) and error.orig.diag.constraint_name == "uq_users_login":
            logger.info('{"event":"registration_login_taken"}')
            raise HTTPException(409, "Этот логин уже занят.") from None
        logger.error('{"event":"registration_db_error"}')
        raise HTTPException(500, "Регистрация временно недоступна.") from None

    logger.info('{"event":"registration_succeeded"}')
    return {"message": "Учётная запись создана."}
