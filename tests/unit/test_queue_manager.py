from datetime import datetime, timedelta

import pytest

from services.gateway.queue_manager import QueueManager
from shared.models import AnalysisRequest, JobStatus, QueueJob


@pytest.mark.asyncio
async def test_queue_returns_high_priority_jobs_first() -> None:
    queue = QueueManager(capacity=10, ttl_seconds=600, max_concurrent_jobs=2)
    low = QueueJob(
        ws_client_id="client-a",
        request=AnalysisRequest(
            service_name="api",
            start_ts=datetime.utcnow() - timedelta(minutes=30),
            end_ts=datetime.utcnow(),
            log_text="ERROR database timeout while fetching customer record",
            callstack="Traceback: timeout at db connector",
            priority=5,
        ),
    )
    high = QueueJob(
        ws_client_id="client-b",
        request=AnalysisRequest(
            service_name="api",
            start_ts=datetime.utcnow() - timedelta(minutes=30),
            end_ts=datetime.utcnow(),
            log_text="ERROR database timeout while fetching customer record",
            callstack="Traceback: timeout at db connector",
            priority=1,
        ),
    )
    await queue.enqueue(low)
    await queue.enqueue(high)

    next_job = await queue.next_job()

    assert next_job.job_id == high.job_id
    assert next_job.status == JobStatus.running
