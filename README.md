# LogSense AI

LogSense AI is a Groq-powered log review platform scaffolded from the `LogSense_AI_PRD.docx` product requirements document. This repo gives you the v1 foundation for:

- REST log ingestion and service/session endpoints
- WebSocket-driven analysis jobs with an in-memory priority queue
- A dedicated MCP-style tool service boundary for log and metadata access
- A LangGraph-based agent pipeline for review, summary, and trigger generation
- Groq-backed LLM configuration through `langchain-groq`

## What is in this scaffold

This first pass focuses on the foundation milestone from the PRD:

- Project layout aligned to the proposed repository structure
- Shared settings and models
- FastAPI gateway with WebSocket protocol and background queue dispatcher
- MCP server skeleton with typed tool registry
- LangGraph pipeline skeleton with Groq model factory
- Docker Compose for local infrastructure

The database-backed persistence and full MCP transport are intentionally left as the next implementation steps. The code keeps those boundaries in place so we can fill them in without major rewrites.

## Groq model defaults

The repo is configured to use three Groq models by default:

- `openai/gpt-oss-120b` for the review agent
- `llama-3.1-8b-instant` for the summary agent
- `openai/gpt-oss-20b` for the trigger agent

These are all configurable through environment variables in `.env`.

## Quick start

1. Copy `.env.example` to `.env` and set `GROQ_API_KEY`.
2. Start the local stack with Docker Compose.
3. Run the gateway and MCP server.

Example commands:

```bash
docker compose up -d postgres mongo
uvicorn services.mcp_server.main:app --reload --port 8100
uvicorn services.gateway.main:app --reload --port 8000
```

## Next build steps

1. Implement MongoDB writes in `/api/logs/ingest`.
2. Add PostgreSQL models and Alembic migrations for services, sessions, reviews, summaries, and triggers.
3. Replace the HTTP tool shim with full MCP SDK transport.
4. Add end-to-end tests covering WebSocket job execution and real persistence.

