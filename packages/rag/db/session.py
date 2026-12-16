"""Engine and session helpers (synchronous SQLAlchemy 2 + psycopg 3, see D-031)."""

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
