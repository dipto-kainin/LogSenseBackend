# Groq Architecture Notes

## PRD to implementation mapping

The PRD assumes a LangGraph plus MCP architecture and originally names `GPT-4o` as the default LLM. This scaffold keeps the same orchestration pattern but swaps the model layer to Groq through `langchain-groq`.

## Why Groq fits this project

LogSense AI has three LLM-heavy steps:

- Review raw logs and produce structured JSON
- Summarize the structured review for humans
- Generate ranked trigger suggestions

Those steps benefit from low latency because the results are streamed live over WebSockets. Groq is a strong fit for that requirement.

## Recommended model split

### Review agent

Use `openai/gpt-oss-120b`.

Why:

- strongest reasoning option among the default production models
- better fit for structured anomaly analysis and evidence-heavy triggering
- large context window for big log windows

### Summary agent

Use `llama-3.1-8b-instant`.

Why:

- cheap and very fast
- summarization is lower risk than review classification
- keeps user-facing latency down

### Trigger agent

Use `openai/gpt-oss-20b`.

Why:

- good balance between speed and reasoning
- suitable for ranking candidate actions once the review step has already structured the problem

## Alternatives

- Lowest-cost mode: use `llama-3.1-8b-instant` for all three agents.
- Highest-quality mode: use `openai/gpt-oss-120b` for review and trigger generation.
- Future option: if you want built-in tool orchestration from the model side, evaluate `groq/compound`, but keep the current app-owned orchestration as the default for predictable behavior.

## Implementation note

The code uses `ChatGroq` so we can keep LangChain and LangGraph abstractions from the PRD while changing only the provider configuration layer.

