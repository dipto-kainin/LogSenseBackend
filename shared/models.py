from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class LogLevel(str, Enum):
    debug = "debug"
    info = "info"
    warn = "warn"
    warning = "warning"
    error = "error"
    critical = "critical"


class JobStatus(str, Enum):
    queued = "queued"
    running = "running"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"
    expired = "expired"


class TimeWindow(BaseModel):
    start_ts: datetime
    end_ts: datetime


class LogEntry(BaseModel):
    timestamp: datetime
    service_name: str
    level: LogLevel
    message: str
    trace_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class LogBatchIngestRequest(BaseModel):
    logs: list[LogEntry] = Field(min_length=1, max_length=1000)


class ServiceCreate(BaseModel):
    name: str
    environment: str = "production"
    owner: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ServiceRecord(ServiceCreate):
    id: str = Field(default_factory=lambda: str(uuid4()))
    created_at: datetime = Field(default_factory=datetime.utcnow)


class AnalysisRequest(BaseModel):
    service_name: str
    start_ts: datetime
    end_ts: datetime
    log_text: str | None = Field(default=None, max_length=50000)
    callstack: str | None = Field(default=None, max_length=20000)
    priority: int = Field(default=3, ge=1, le=5)


class ReviewAnomaly(BaseModel):
    timestamp: datetime
    level: LogLevel
    message: str
    service: str
    anomaly_type: str
    severity: str


class ErrorCluster(BaseModel):
    pattern_template: str
    count: int
    first_seen: datetime
    last_seen: datetime
    example_messages: list[str] = Field(default_factory=list)


class CrashLoop(BaseModel):
    service: str
    component: str
    restart_count: int
    window_minutes: int


class LatencySpike(BaseModel):
    endpoint: str
    p99_ms: float
    avg_ms: float
    spike_factor: float


class ReviewResult(BaseModel):
    anomalies: list[ReviewAnomaly] = Field(default_factory=list)
    error_clusters: list[ErrorCluster] = Field(default_factory=list)
    crash_loops: list[CrashLoop] = Field(default_factory=list)
    latency_spikes: list[LatencySpike] = Field(default_factory=list)
    total_errors: int = 0
    total_warnings: int = 0
    total_info: int = 0
    health_score: float = Field(default=1.0, ge=0.0, le=1.0)


class TriggerSuggestion(BaseModel):
    title: str
    description: str
    severity: str
    action_type: str
    confidence: float = Field(ge=0.0, le=1.0)
    supporting_evidence: list[str] = Field(default_factory=list)


class TriggerSuggestionList(BaseModel):
    triggers: list[TriggerSuggestion] = Field(default_factory=list)


class SessionResult(BaseModel):
    job_id: str
    session_id: str
    service_name: str
    review_result: ReviewResult | None = None
    summary_text: str | None = None
    triggers: list[TriggerSuggestion] = Field(default_factory=list)
    status: JobStatus
    created_at: datetime = Field(default_factory=datetime.utcnow)


class QueueJob(BaseModel):
    job_id: str = Field(default_factory=lambda: str(uuid4()))
    ws_client_id: str
    request: AnalysisRequest
    enqueued_at: datetime = Field(default_factory=datetime.utcnow)
    retry_count: int = 0
    status: JobStatus = JobStatus.queued


class WebSocketEnvelope(BaseModel):
    type: str
    payload: dict[str, Any] = Field(default_factory=dict)
