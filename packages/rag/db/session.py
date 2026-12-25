"""Engine and session helpers (synchronous SQLAlchemy 2 + psycopg 3, see D-031)."""

from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from rag.core.config import get_settings

CONNECT_TIMEOUT_SECONDS = 10  # fail fast instead of waiting for the OS default (about 21 s)


def to_sqlalchemy_url(url: str) -> str:
    """Accept a plain ``postgresql://`` URL and select the psycopg 3 driver."""
    for plain in ("postgresql://", "postgres://"):
        if url.startswith(plain):
            return "postgresql+psycopg://" + url[len(plain) :]
    return url


def make_engine(url: str | None = None, *, echo: bool = False) -> Engine:
    """Create an engine from ``url`` or from ``Settings.database_url``."""
    if url is None:
        secret = get_settings().database_url
        if secret is None:
            raise RuntimeError("DATABASE_URL is not configured (see .env.example)")
        url = secret.get_secret_value()
    return create_engine(
        to_sqlalchemy_url(url),
        echo=echo,
        pool_pre_ping=True,
        connect_args={"connect_timeout": CONNECT_TIMEOUT_SECONDS},
    )


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(engine, expire_on_commit=False)


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    """Process-wide session factory of the running application (API and workers).

    Uses ``RUNTIME_DATABASE_URL`` (restricted login) when set, otherwise ``DATABASE_URL``.
    """
    settings = get_settings()
    secret = settings.runtime_database_url or settings.database_url
    if secret is None:
        raise RuntimeError("RUNTIME_DATABASE_URL / DATABASE_URL is not configured")
    return make_session_factory(make_engine(secret.get_secret_value()))
