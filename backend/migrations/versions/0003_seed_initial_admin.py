"""Create the first administrator using local configuration."""

import os
import re

import sqlalchemy as sa
from alembic import op
from argon2 import PasswordHasher, Type

revision = "0003_seed_initial_admin"
down_revision = "0002_seed_roles"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if op.get_context().as_sql:
        raise RuntimeError("The administrator seed requires a live database.")

    login = os.environ.get("INITIAL_ADMIN_LOGIN", "")
    password = os.environ.get("INITIAL_ADMIN_PASSWORD", "")
    if not re.fullmatch(r"[a-zA-Z0-9._-]{3,32}", login):
        raise RuntimeError("Set INITIAL_ADMIN_LOGIN to a valid login (3–32 characters).")
    if not (
        len(password) >= 8
        and any(char.isupper() for char in password)
        and any(char.islower() for char in password)
        and any(char.isdigit() for char in password)
        and any(not char.isalnum() and not char.isspace() for char in password)
    ):
        raise RuntimeError(
            "Set INITIAL_ADMIN_PASSWORD to at least 8 characters with uppercase, "
            "lowercase, a digit, and a special character."
        )

    hasher = PasswordHasher(
        time_cost=int(os.environ.get("ARGON2_TIME_COST", "3")),
        memory_cost=int(os.environ.get("ARGON2_MEMORY_COST", "65536")),
        parallelism=int(os.environ.get("ARGON2_PARALLELISM", "4")),
        type=Type.ID,
    )
    connection = op.get_bind()
    roles = sa.table("roles", sa.column("id"), sa.column("name"))
    users = sa.table(
        "users", sa.column("id"), sa.column("login"), sa.column("password_hash")
    )
    user_roles = sa.table("user_roles", sa.column("user_id"), sa.column("role_id"))

    role_id = connection.execute(
        sa.select(roles.c.id).where(roles.c.name == "admin")
    ).scalar_one()
    user_id = connection.execute(
        users.insert()
        .values(login=login, password_hash=hasher.hash(password))
        .returning(users.c.id)
    ).scalar_one()
    connection.execute(user_roles.insert().values(user_id=user_id, role_id=role_id))


def downgrade() -> None:
    raise RuntimeError("The initial administrator migration cannot be downgraded safely.")
