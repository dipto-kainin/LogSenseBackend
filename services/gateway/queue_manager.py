from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from shared.models import JobStatus, QueueJob


@dataclass(order=True)
class PrioritizedJob:
    priority: int
    enqueued_at: float
    job: QueueJob = field(compare=False)


class QueueManager:
    def __init__(self, capacity: int, ttl_seconds: int, max_concurrent_jobs: int) -> None:
        self.capacity = capacity
        self.ttl_seconds = ttl_seconds
        self.max_concurrent_jobs = max_concurrent_jobs
        self._queue: asyncio.PriorityQueue[PrioritizedJob] = asyncio.PriorityQueue(maxsize=capacity)
        self._jobs: dict[str, QueueJob] = {}
        self._active_jobs: set[str] = set()

    async def enqueue(self, job: QueueJob) -> int:
        if self._queue.full():
            raise RuntimeError("Queue capacity reached")
        self._jobs[job.job_id] = job
        await self._queue.put(
            PrioritizedJob(
                priority=job.request.priority,
                enqueued_at=job.enqueued_at.timestamp(),
                job=job,
            )
        )
        return self._queue.qsize()

    async def next_job(self) -> QueueJob:
        prioritized = await self._queue.get()
        job = prioritized.job
        if job.status == JobStatus.cancelled:
            self._queue.task_done()
            return await self.next_job()
        if datetime.utcnow() - job.enqueued_at > timedelta(seconds=self.ttl_seconds):
            job.status = JobStatus.expired
            self._queue.task_done()
            return job
        job.status = JobStatus.running
        self._active_jobs.add(job.job_id)
        return job

    def finish_job(self, job_id: str) -> None:
        self._active_jobs.discard(job_id)
        self._queue.task_done()

    def cancel(self, job_id: str) -> bool:
        job = self._jobs.get(job_id)
        if job is None:
            return False
        job.status = JobStatus.cancelled
        self._active_jobs.discard(job_id)
        return True

    def get(self, job_id: str) -> QueueJob | None:
        return self._jobs.get(job_id)

    def snapshot(self) -> dict[str, int]:
        return {
            "queued_jobs": self._queue.qsize(),
            "active_jobs": len(self._active_jobs),
            "known_jobs": len(self._jobs),
        }

