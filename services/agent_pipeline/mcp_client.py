from __future__ import annotations

from typing import Any

import httpx

from shared.config import Settings


class MCPClient:
    def __init__(self, settings: Settings) -> None:
        self._client = httpx.AsyncClient(base_url=settings.mcp_base_url, timeout=30.0)

    async def close(self) -> None:
        await self._client.aclose()

    async def call_tool(self, tool_name: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            response = await self._client.post(f"/tools/{tool_name}", json=payload)
        except httpx.ConnectError as exc:
            raise RuntimeError(
                "Could not reach the MCP server at "
                f"{self._client.base_url}. Check MCP_BASE_URL and make sure the MCP server is running. "
                "Use http://localhost:8100 for local runs and the Docker service name only inside Docker Compose."
            ) from exc
        response.raise_for_status()
        body = response.json()
        return body["result"]
