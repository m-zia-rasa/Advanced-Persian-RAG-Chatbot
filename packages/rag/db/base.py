"""Declarative base with a fixed constraint naming convention (stable Alembic migrations)."""

from enum import StrEnum

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_N_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def in_list(column: str, enum: type[StrEnum]) -> str:
    """SQL ``column IN ('a', 'b', ...)`` built from an enum so code and DB cannot drift."""
    values = ", ".join(f"'{member.value}'" for member in enum)
    return f"{column} IN ({values})"
