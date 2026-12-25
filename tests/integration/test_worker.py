"""Worker path (steps 1.7/1.8): tenant scoping, idempotent jobs, real broker round trip."""

import threading
import uuid
from collections.abc import Iterator

import pytest
import sqlalchemy as sa

from rag.core.config import Settings
from rag.core.enums import JobState
from rag.db.models import DocumentRevision, IngestionJob
from rag.db.rls import tenant_session
from rag.worker.app import make_celery
from rag.worker.jobs import claim_job, transition
from rag.worker.tasks import tenant_document_count

from .conftest import World


@pytest.fixture
def worker_db(world: World, monkeypatch: pytest.MonkeyPatch) -> World:
    """Make worker code use the restricted runtime login of the test database."""
    factory = world.runtime_factory()
    monkeypatch.setattr("rag.worker.tenant_task.get_session_factory", lambda: factory)
    return world


def revision_of(world: World, doc: str) -> uuid.UUID:
    with world.admin_session() as db:
        return db.scalars(
            sa.select(DocumentRevision.id).where(
                DocumentRevision.document_id == world.document[doc]
            )
        ).one()


# ---------- tenant scoping inside tasks ----------
def run(tenant_id: uuid.UUID) -> int:
    result = tenant_document_count.apply(kwargs={"tenant_id": str(tenant_id)})
    return int(result.get(propagate=True))


def test_a_task_sees_only_the_data_of_its_tenant(worker_db: World) -> None:
    assert run(worker_db.tenant["a"]) == 3
    assert run(worker_db.tenant["b"]) == 1
    assert run(worker_db.tenant["c"]) == 0
    assert run(uuid.uuid4()) == 0


def test_alternating_tenants_in_one_process_never_mix(worker_db: World) -> None:
    for _ in range(10):
        assert run(worker_db.tenant["a"]) == 3
        assert run(worker_db.tenant["b"]) == 1


# ---------- idempotent jobs ----------
def test_claiming_the_same_job_twice_returns_the_same_row(worker_db: World) -> None:
    tenant, rev = worker_db.tenant["a"], revision_of(worker_db, "a_public")
    key = f"test-claim-{uuid.uuid4()}"
    with tenant_session(worker_db.runtime_factory(), tenant) as db:
        first, created_first = claim_job(db, tenant_id=tenant, revision_id=rev, idempotency_key=key)
        second, created_second = claim_job(
            db, tenant_id=tenant, revision_id=rev, idempotency_key=key
        )
        assert (created_first, created_second) == (True, False)
        assert first.id == second.id
        assert first.state == JobState.QUEUED.value


def test_job_state_transitions_follow_the_state_machine(worker_db: World) -> None:
    tenant, rev = worker_db.tenant["a"], revision_of(worker_db, "a_public")
    with tenant_session(worker_db.runtime_factory(), tenant) as db:
        job, _ = claim_job(
            db, tenant_id=tenant, revision_id=rev, idempotency_key=f"t-{uuid.uuid4()}"
        )
        assert not transition(db, job.id, JobState.SUCCEEDED)  # cannot skip "running"
        assert transition(db, job.id, JobState.RUNNING)
        assert not transition(db, job.id, JobState.RUNNING)  # already running
        assert transition(db, job.id, JobState.FAILED, error_code="parse", error_detail="boom")
        assert transition(db, job.id, JobState.RUNNING)  # retry after failure
        assert transition(db, job.id, JobState.SUCCEEDED)
        assert not transition(db, job.id, JobState.FAILED)  # finished jobs stay finished
        row = db.get(IngestionJob, job.id)
        assert row is not None
        db.refresh(row)
        assert (row.state, row.attempt, row.error_code) == ("succeeded", 2, None)


def test_concurrent_claims_create_exactly_one_job(worker_db: World) -> None:
    tenant, rev = worker_db.tenant["a"], revision_of(worker_db, "a_public")
    key = f"race-{uuid.uuid4()}"
    results: list[bool] = []
    lock = threading.Lock()

    def attempt() -> None:
        with tenant_session(worker_db.runtime_factory(), tenant) as db:
            _, created = claim_job(db, tenant_id=tenant, revision_id=rev, idempotency_key=key)
        with lock:
            results.append(created)

    threads = [threading.Thread(target=attempt) for _ in range(8)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert sorted(results) == [False] * 7 + [True]


def test_concurrent_workers_cannot_both_start_the_same_job(worker_db: World) -> None:
    tenant, rev = worker_db.tenant["a"], revision_of(worker_db, "a_public")
    with tenant_session(worker_db.runtime_factory(), tenant) as db:
        job_id = claim_job(
            db, tenant_id=tenant, revision_id=rev, idempotency_key=f"run-{uuid.uuid4()}"
        )[0].id
    wins: list[bool] = []
    lock = threading.Lock()

    def start() -> None:
        with tenant_session(worker_db.runtime_factory(), tenant) as db:
            moved = transition(db, job_id, JobState.RUNNING)
        with lock:
            wins.append(moved)

    threads = [threading.Thread(target=start) for _ in range(8)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert wins.count(True) == 1


def test_a_tenant_cannot_claim_or_change_jobs_of_another_tenant(worker_db: World) -> None:
    tenant_a, tenant_b = worker_db.tenant["a"], worker_db.tenant["b"]
    rev_a = revision_of(worker_db, "a_public")
    with tenant_session(worker_db.runtime_factory(), tenant_a) as db:
        job_id = claim_job(
            db, tenant_id=tenant_a, revision_id=rev_a, idempotency_key=f"iso-{uuid.uuid4()}"
        )[0].id
    with tenant_session(worker_db.runtime_factory(), tenant_b) as db:
        assert not transition(db, job_id, JobState.RUNNING)  # invisible to tenant B
        assert db.scalars(sa.select(IngestionJob.id)).all() == []


# ---------- real broker (Valkey/Redis) ----------
@pytest.fixture(scope="module")
def broker_url() -> Iterator[str]:
    import redis

    secret = Settings().redis_url
    if secret is None:
        pytest.skip("REDIS_URL not set - run `python scripts/tasks.py up`")
    url = secret.get_secret_value()
    try:
        redis.Redis.from_url(url, socket_connect_timeout=3).ping()
    except redis.RedisError as exc:
        pytest.skip(f"queue server not reachable ({exc})")
    yield url


def test_task_round_trip_through_a_real_broker(worker_db: World, broker_url: str) -> None:
    from celery.contrib.testing.worker import start_worker

    app = make_celery(broker_url)
    task = app.tasks["rag.tenant.document_count"]
    with start_worker(app, pool="solo", perform_ping_check=False, loglevel="WARNING"):
        a = task.apply_async(kwargs={"tenant_id": str(worker_db.tenant["a"])})
        b = task.apply_async(kwargs={"tenant_id": str(worker_db.tenant["b"])})
        assert a.get(timeout=30) == 3
        assert b.get(timeout=30) == 1
        with pytest.raises(Exception, match="tenant_id"):
            task.apply_async(kwargs={})
