# LogSense AI Frontend Specification

## Goal

Build a simple incident analysis client for the existing FastAPI gateway. The frontend should let a user submit a service name, time window, priority, optional pasted logs, and optional callstack, then stream progress and display the final review, summary, and trigger suggestions.

## Primary screen

Use a single-page layout with two panels:

- Left panel: analysis request form
- Right panel: live job status and results

## Request form

Required fields:

- `service_name` as a text input
- `start_ts` as an ISO datetime input
- `end_ts` as an ISO datetime input

Optional fields:

- `priority` as a select or segmented control with values `1` to `5`
- `log_text` as a multiline textarea for pasted logs or incident snippets
- `callstack` as a multiline textarea for pasted stack traces

Recommended field rules:

- `service_name`: 2 to 100 characters
- `start_ts` must be before `end_ts`
- `log_text`: up to 50,000 characters
- `callstack`: up to 20,000 characters

## WebSocket contract

Connect to:

- `ws://localhost:8000/ws`

Client send events:

```json
{
  "type": "analyse",
  "payload": {
    "service_name": "payments-api",
    "start_ts": "2026-04-19T10:00:00Z",
    "end_ts": "2026-04-19T10:30:00Z",
    "priority": 2,
    "log_text": "ERROR db timeout while processing charge\\nWARN retrying request",
    "callstack": "Traceback (most recent call last):\\n  ..."
  }
}
```

Server receive events:

- `connected`
- `auth_ok`
- `queued`
- `started`
- `progress`
- `completed`
- `failed`
- `cancelled`
- `expired`
- `error`

## Result states

Queued state should show:

- job id
- queue position
- estimated wait time

Progress state should show:

- current stage
- `percent_complete`
- latest stage message

Completed state should show:

- submitted `log_text` if present
- submitted `callstack` if present
- structured `review_result`
- generated `summary_text`
- ranked `triggers`

Failed state should show:

- error code
- failure message

## Suggested components

- `AnalysisForm`
- `LogTextarea`
- `CallstackTextarea`
- `QueueStatusCard`
- `PipelineProgress`
- `ReviewResultPanel`
- `SummaryPanel`
- `TriggersPanel`

## UX notes

- Prefill the time window with the last 30 minutes
- Keep the `log_text` textarea visible by default because pasted logs are part of the main workflow
- Keep the `callstack` textarea visible by default because it is now part of the main workflow
- Disable submit while a job is active for the current socket
- Allow copy actions for summary and triggers
- Preserve the most recent payload in local storage
