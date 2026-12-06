"""Bridge MCP 2026-07-28 requests to the INE server's 2025 session protocol."""

import asyncio
import json
import time

import httpx
from starlette.responses import JSONResponse

from .store import digest

MODERN_VERSION = "2026-07-28"
LEGACY_VERSION = "2025-03-26"


def rpc_result(request_id, result):
    return JSONResponse({"jsonrpc": "2.0", "id": request_id, "result": result})


def rpc_error(request_id, code, message, status=200):
    return JSONResponse(
        {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}},
        status_code=status,
    )


def parse_response(response: httpx.Response):
    response.raise_for_status()
    if response.headers.get("content-type", "").startswith("text/event-stream"):
        data = next((line[6:] for line in response.text.splitlines() if line.startswith("data: ")), None)
        if data is None:
            raise ValueError("Missing MCP response")
        return json.loads(data)
    return response.json()


class ModernBridge:
    def __init__(self):
        self.sessions: dict[str, tuple[asyncio.Lock, str | None, float]] = {}

    async def handle(self, request, user_id: str, upstream: str, body: bytes):
        try:
            message = json.loads(body)
            request_id = message["id"]
            method = message["method"]
            params = message.get("params", {})
            meta = params.get("_meta", {})
            if not isinstance(meta, dict) or meta.get("io.modelcontextprotocol/protocolVersion") != MODERN_VERSION:
                return rpc_error(request_id, -32602, "Invalid MCP protocol metadata", 400)
        except (ValueError, KeyError, TypeError, AttributeError):
            return rpc_error(None, -32600, "Invalid MCP request", 400)

        if method == "server/discover":
            return rpc_result(request_id, {
                "resultType": "complete",
                "supportedVersions": [MODERN_VERSION],
                "capabilities": {"tools": {}},
                "instructions": "Consulta datos oficiales del INE siguiendo el orden indicado por las cinco herramientas. Cita la tabla y el periodo de origen.",
                "ttlMs": 0,
                "cacheScope": "private",
                "_meta": {"io.modelcontextprotocol/serverInfo": {"name": "wairua-ine", "version": "1.0.0"}},
            })
        if method not in ("tools/list", "tools/call"):
            return rpc_error(request_id, -32601, "Method not found")

        key = digest(user_id)
        now = time.time()
        if len(self.sessions) > 500:
            self.sessions = {k: v for k, v in self.sessions.items() if v[2] > now}
        if key not in self.sessions or self.sessions[key][2] <= now:
            self.sessions[key] = (asyncio.Lock(), None, now + 3600)
        lock, _, expires = self.sessions[key]
        async with lock:
            _, session_id, _ = self.sessions[key]
            try:
                if session_id is None:
                    session_id = await self._initialize(request.app.state.http, upstream)
                    self.sessions[key] = (lock, session_id, expires)
                forwarded = {"jsonrpc": "2.0", "id": request_id, "method": method, "params": {k: v for k, v in params.items() if k != "_meta"}}
                result = await self._post(request.app.state.http, upstream, session_id, forwarded)
            except (httpx.HTTPError, ValueError, KeyError):
                self.sessions[key] = (lock, None, expires)
                return rpc_error(request_id, -32603, "INE MCP upstream unavailable", 502)

        if "error" in result:
            return JSONResponse(result)
        payload = result.get("result", {})
        payload["resultType"] = "complete"
        if method == "tools/list":
            payload["ttlMs"] = 0
            payload["cacheScope"] = "private"
            for tool in payload.get("tools", []):
                tool.setdefault("_meta", {})["securitySchemes"] = [
                    {"type": "oauth2", "scopes": ["ine:read"]}
                ]
        return rpc_result(request_id, payload)

    async def _initialize(self, client: httpx.AsyncClient, upstream: str) -> str:
        headers = self._headers(None)
        response = await client.post(upstream, headers=headers, json={
            "jsonrpc": "2.0", "id": 0, "method": "initialize",
            "params": {"protocolVersion": LEGACY_VERSION, "capabilities": {}, "clientInfo": {"name": "wairua-modern-bridge", "version": "1.0.0"}},
        })
        parse_response(response)
        session_id = response.headers.get("mcp-session-id")
        if not session_id:
            raise ValueError("INE MCP did not provide a session")
        await client.post(upstream, headers=self._headers(session_id), json={
            "jsonrpc": "2.0", "method": "notifications/initialized"
        })
        return session_id

    async def _post(self, client: httpx.AsyncClient, upstream: str, session_id: str, payload: dict):
        response = await client.post(upstream, headers=self._headers(session_id), json=payload)
        return parse_response(response)

    @staticmethod
    def _headers(session_id: str | None) -> dict[str, str]:
        headers = {
            "accept": "application/json, text/event-stream",
            "content-type": "application/json",
            "mcp-protocol-version": LEGACY_VERSION,
        }
        if session_id:
            headers["mcp-session-id"] = session_id
        return headers
