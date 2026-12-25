import uuid

import pytest

from rag.core.enums import JobState
from rag.worker.app import make_celery
from rag.worker.jobs import ALLOWED_FROM
from rag.worker.tasks import ping, tenant_document_count
from rag.worker.tenant_task import MissingTenantContext, require_tenant_id


def test_a_valid_tenant_id_is_parsed() -> None:
    tid = uuid.uuid4()
    assert require_tenant_id({"tenant_id": str(tid)}) == tid
    assert require_tenant_id({"tenant_id": tid}) == tid


@pytest.mark.parametrize("kwargs", [None, {}, {"tenant_id": None}, {"tenant_id": "nope"}, {"x": 1}])
def test_missing_or_invalid_tenant_ids_are_refused(kwargs: dict[str, object] | None) -> None:
    with pytest.raises(MissingTenantContext):
        require_tenant_id(kwargs)


def test_tenant_tasks_cannot_be_enqueued_without_a_tenant() -> None:
    with pytest.raises(MissingTenantContext):
        tenant_document_count.apply_async(kwargs={})
    with pytest.raises(MissingTenantContext):
        tenant_document_count.apply_async(kwargs={"tenant_id": "not-a-uuid"})
    with pytest.raises(MissingTenantContext):
        tenant_document_count.delay()


def test_tenant_tasks_cannot_run_directly_without_a_tenant() -> None:
    with pytest.raises(MissingTenantContext):
        tenant_document_count()


def test_ping_runs_without_tenant_context() -> None:
    assert ping.apply().get() == "pong"


def test_celery_configuration_is_safe_and_durable() -> None:
    conf = make_celery("memory://").conf
    assert conf.task_acks_late is True
    assert conf.task_reject_on_worker_lost is True
    assert conf.worker_prefetch_multiplier == 1
    assert list(conf.accept_content) == ["json"]
    assert conf.task_serializer == "json"


def test_job_state_machine_is_closed() -> None:
    assert ALLOWED_FROM[JobState.RUNNING] == {JobState.QUEUED, JobState.FAILED}
    assert ALLOWED_FROM[JobState.SUCCEEDED] == {JobState.RUNNING}
    assert JobState.QUEUED not in ALLOWED_FROM  # nothing may move *to* queued
    for finished in (JobState.SUCCEEDED, JobState.CANCELLED):
        assert all(finished not in sources for sources in ALLOWED_FROM.values())
