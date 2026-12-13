"""Alembic environment: online/offline migrations for the platform database."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

import rag.db.models  # noqa: F401  (registers all tables on Base.metadata)
from rag.core.config import get_settings
from rag.db.base import Base
from rag.db.session import to_sqlalchemy_url

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = Base.metadata


def _database_url() -> str:
    explicit = config.get_main_option("sqlalchemy.url")
    if explicit:
        return to_sqlalchemy_url(explicit)
    secret = get_settings().database_url
    if secret is None:
        raise RuntimeError("DATABASE_URL is not configured (copy .env.example to .env)")
    return to_sqlalchemy_url(secret.get_secret_value())


def run_migrations_offline() -> None:
    context.configure(
        url=_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    section = config.get_section(config.config_ini_section, {})
    section["sqlalchemy.url"] = _database_url()
    connectable = engine_from_config(section, prefix="sqlalchemy.", poolclass=pool.NullPool)
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
