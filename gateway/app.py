"""Expose the official INE MCP only to verified Telegram group members."""

import os
import logging
import traceback
from contextlib import asynccontextmanager

import httpx
import jwt
from mcp.server.auth.routes import create_auth_routes, create_protected_resource_routes
from mcp.server.auth.settings import ClientRegistrationOptions
from pydantic import AnyHttpUrl
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, PlainTextResponse, RedirectResponse, StreamingResponse
from starlette.routing import Route

from .auth import TelegramOAuthProvider
from .modern import ModernBridge, MODERN_VERSION
from .store import Store

logger = logging.getLogger(__name__)


def required_secret(name: str) -> str:
    path = os.environ.get(name + "_FILE")
    value = open(path, encoding="utf-8").read().strip() if path else os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing {name}")
    return value


ORIGIN = os.environ.get("PUBLIC_ORIGIN", "https://ine.cvamarosa.cloud").rstrip("/")
UPSTREAM = os.environ.get("MCP_UPSTREAM", "http://ine-mcp:8000/mcp")
provider = TelegramOAuthProvider(
    store=Store(os.environ.get("OAUTH_DB", "/data/oauth.sqlite3")),
    origin=ORIGIN,
    telegram_client_id=required_secret("TELEGRAM_CLIENT_ID"),
    telegram_client_secret=required_secret("TELEGRAM_CLIENT_SECRET"),
    bot_token=required_secret("TELEGRAM_BOT_TOKEN"),
    group_id=required_secret("TELEGRAM_GROUP_ID"),
)
modern_bridge = ModernBridge()


@asynccontextmanager
async def lifespan(app: Starlette):
    app.state.http = httpx.AsyncClient(timeout=httpx.Timeout(connect=10, read=None, write=30, pool=10))
    try:
        yield
    finally:
        await app.state.http.aclose()


async def telegram_callback(request: Request):
    state = request.query_params.get("state", "")
    code = request.query_params.get("code", "")
    if request.query_params.get("error") or not state or not code:
        return PlainTextResponse("Acceso cancelado o incompleto.", status_code=400)
    try:
        redirect = await provider.complete_telegram_login(state, code)
    except PermissionError:
        return PlainTextResponse("Tu cuenta de Telegram no pertenece al grupo autorizado.", status_code=403)
    except (ValueError, KeyError, httpx.HTTPError, jwt.PyJWTError) as exc:
        location = " > ".join(
            f"{frame.name}:{frame.lineno}" for frame in traceback.extract_tb(exc.__traceback__)[-3:]
        )
        logger.warning("Telegram callback failed: %s at %s", type(exc).__name__, location)
        return PlainTextResponse("No se pudo completar el acceso. Inténtalo otra vez.", status_code=400)
    return RedirectResponse(redirect, status_code=302)


async def mcp_proxy(request: Request):
    auth = request.headers.get("authorization", "")
    if not auth.startswith("Bearer ") or len(auth) < 20:
        return JSONResponse(
            {"error": "authorization_required"},
            status_code=401,
            headers={
                "WWW-Authenticate": f'Bearer resource_metadata="{ORIGIN}/.well-known/oauth-protected-resource/mcp"'
            },
        )
    access = await provider.load_access_token(auth[7:])
    if (
        access is None
        or access.resource not in (ORIGIN, ORIGIN + "/mcp")
        or "ine:read" not in access.scopes
        or not access.subject
    ):
        return JSONResponse({"error": "invalid_token"}, status_code=401)
    if not await provider.is_member(access.subject):
        return JSONResponse({"error": "group_membership_required"}, status_code=403)

    forward_headers = {}
    for key in ("content-type", "accept", "mcp-session-id", "mcp-protocol-version", "last-event-id"):
        if key in request.headers:
            forward_headers[key] = request.headers[key]
    forward_headers["accept-encoding"] = "identity"
    body = await request.body()
    if len(body) > 1024 * 1024:
        return JSONResponse({"error": "request_too_large"}, status_code=413)
    if request.method == "POST" and request.headers.get("mcp-protocol-version") == MODERN_VERSION:
        return await modern_bridge.handle(request, access.subject, UPSTREAM, body)
    upstream_request = request.app.state.http.build_request(
        request.method, UPSTREAM, headers=forward_headers, content=body
    )
    try:
        response = await request.app.state.http.send(upstream_request, stream=True)
    except httpx.HTTPError:
        return JSONResponse({"error": "upstream_unavailable"}, status_code=503)
    response_headers = {}
    for key in ("content-type", "content-encoding", "mcp-session-id", "mcp-protocol-version", "cache-control"):
        if key in response.headers:
            response_headers[key] = response.headers[key]

    async def content():
        try:
            async for chunk in response.aiter_raw():
                yield chunk
        finally:
            await response.aclose()

    return StreamingResponse(content(), status_code=response.status_code, headers=response_headers)


routes = [
    Route("/auth/telegram/callback", telegram_callback, methods=["GET"]),
    Route("/mcp", mcp_proxy, methods=["GET", "POST", "DELETE"]),
]
routes += create_auth_routes(
    provider,
    AnyHttpUrl(ORIGIN),
    client_registration_options=ClientRegistrationOptions(
        enabled=True, valid_scopes=["ine:read"], default_scopes=["ine:read"]
    ),
)
routes += create_protected_resource_routes(
    AnyHttpUrl(ORIGIN + "/mcp"),
    [AnyHttpUrl(ORIGIN)],
    scopes_supported=["ine:read"],
    resource_name="INE España",
)
app = Starlette(routes=routes, lifespan=lifespan)
