import os
from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.orm import Session


@lru_cache
def get_engine():
    return create_engine(
        os.environ["DATABASE_URL"], pool_pre_ping=True, hide_parameters=True
    )


def get_session():
    with Session(get_engine()) as session:
        yield session
