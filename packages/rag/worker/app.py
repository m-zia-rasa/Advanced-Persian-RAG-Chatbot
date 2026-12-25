"""Celery application. Start a worker with:  celery -A rag.worker.app worker -l info -P solo"""

from __future__ import annotations

from celery import Celery

from rag.core.config import get_settings

TASK_MODULES = ["rag.worker.tasks"]


def make_celery(broker_url: str | None = None) -> Celery:
    """Create the Celery app. Without a broker URL a non-persistent in-memory broker is used,
    which is only useful for tests and eager execution (staging/prod require REDIS_URL)."""
    if broker_url is None:
        secret = get_settings().redis_url
        broker_url = secret.get_secret_value() if secret else "memory://"
    app = Celery("rag", broker=broker_url, backend=None, include=TASK_MODULES)
    app.conf.update(
        task_default_queue="rag",
        task_serializer="json",
        accept_content=["json"],
        result_serializer="json",
        result_expires=3600,
        timezone="UTC",
        enable_utc=True,
        task_acks_late=True,  # redelivered if the worker dies, so tasks must be idempotent
        task_reject_on_worker_lost=True,
        worker_prefetch_multiplier=1,
        task_track_started=True,
        task_time_limit=3600,
        task_soft_time_limit=3300,
        broker_connection_retry_on_startup=True,
        broker_transport_options={"visibility_timeout": 3600},
    )
    if broker_url != "memory://":
        app.conf.result_backend = broker_url
    return app


app = make_celery()
