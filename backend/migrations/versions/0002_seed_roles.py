"""Seed the three roles and their permissions."""

import sqlalchemy as sa
from alembic import op

revision = "0002_seed_roles"
down_revision = "0001_create_tables"
branch_labels = None
depends_on = None

READ = ("tasks:read",)
MODERATE = (*READ, "tasks:create", "tasks:update")
ADMIN = (*MODERATE, "tasks:delete", "roles:manage")
ROLE_PERMISSIONS = {"user": READ, "moderator": MODERATE, "admin": ADMIN}

roles = sa.table("roles", sa.column("id", sa.Integer), sa.column("name", sa.String))
permissions = sa.table(
    "permissions", sa.column("id", sa.Integer), sa.column("code", sa.String)
)
role_permissions = sa.table(
    "role_permissions",
    sa.column("role_id", sa.Integer),
    sa.column("permission_id", sa.Integer),
)


def upgrade() -> None:
    op.bulk_insert(roles, [{"name": name} for name in ROLE_PERMISSIONS])
    op.bulk_insert(permissions, [{"code": code} for code in ADMIN])
    for role, codes in ROLE_PERMISSIONS.items():
        role_id = sa.select(roles.c.id).where(roles.c.name == role).scalar_subquery()
        rows = sa.select(role_id, permissions.c.id).where(permissions.c.code.in_(codes))
        op.execute(role_permissions.insert().from_select(["role_id", "permission_id"], rows))


def downgrade() -> None:
    op.execute(roles.delete().where(roles.c.name.in_(tuple(ROLE_PERMISSIONS))))
    op.execute(permissions.delete().where(permissions.c.code.in_(ADMIN)))
