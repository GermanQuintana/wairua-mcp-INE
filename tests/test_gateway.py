"""Offline checks for the authorization boundary and OAuth code flow."""

import asyncio
import os
import tempfile
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from urllib.parse import parse_qs, urlsplit

from starlette.testclient import TestClient

os.environ.update(
    TELEGRAM_CLIENT_ID="123",
    TELEGRAM_CLIENT_SECRET="dummy",
    TELEGRAM_BOT_TOKEN="dummy",
    TELEGRAM_GROUP_ID="-1001",
    OAUTH_DB=tempfile.mktemp(suffix=".sqlite3"),
)
from gateway.app import app, provider  # noqa: E402
from gateway.auth import pkce_challenge  # noqa: E402


class FakeTelegramResponse:
    def raise_for_status(self):
        pass

    def json(self):
        return {"id_token": "signed-telegram-token"}


class FakeTelegramClient:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        pass

    async def post(self, *_args, **_kwargs):
        return FakeTelegramResponse()


def run():
    verifier = "v" * 43
    redirect_uri = "https://chatgpt.com/connector/oauth/test-callback"
    with TestClient(app) as client:
        assert client.get("/.well-known/oauth-authorization-server").status_code == 200
        assert client.get("/.well-known/oauth-protected-resource/mcp").status_code == 200
        assert client.post("/mcp").status_code == 401
        base = {
            "redirect_uris": [redirect_uri],
            "token_endpoint_auth_method": "client_secret_post",
            "grant_types": ["authorization_code", "refresh_token"],
            "response_types": ["code"],
        }
        bad = {**base, "redirect_uris": ["https://example.com/steal"]}
        assert client.post("/register", json=bad).status_code == 400
        registration = client.post("/register", json=base)
        assert registration.status_code == 201
        registered = registration.json()
        response = client.get(
            "/authorize",
            params={
                "response_type": "code",
                "client_id": registered["client_id"],
                "redirect_uri": redirect_uri,
                "code_challenge": pkce_challenge(verifier),
                "code_challenge_method": "S256",
                "state": "outer-state",
                "resource": "https://ine.cvamarosa.cloud/mcp",
                "scope": "ine:read",
            },
            follow_redirects=False,
        )
        assert response.status_code == 302
        state = parse_qs(urlsplit(response.headers["location"]).query)["state"][0]
        with (
            patch("gateway.auth.httpx.AsyncClient", return_value=FakeTelegramClient()),
            patch.object(provider.jwks, "get_signing_key_from_jwt", return_value=SimpleNamespace(key="public-key")),
            patch("gateway.auth.jwt.decode", return_value={"id": 123456789}),
            patch.object(provider, "is_member", new=AsyncMock(return_value=True)),
        ):
            callback_uri = asyncio.run(provider.complete_telegram_login(state, "telegram-code"))
        assert urlsplit(callback_uri).netloc == "chatgpt.com"
        assert parse_qs(urlsplit(callback_uri).query)["state"] == ["outer-state"]
        code = parse_qs(urlsplit(callback_uri).query)["code"][0]
        token_data = {
            "grant_type": "authorization_code",
            "client_id": registered["client_id"],
            "client_secret": registered["client_secret"],
            "code": code,
            "code_verifier": verifier,
            "redirect_uri": redirect_uri,
            "resource": "https://ine.cvamarosa.cloud/mcp",
        }
        wrong = client.post("/token", data={**token_data, "code_verifier": "wrong"})
        assert wrong.status_code == 400
        token = client.post("/token", data=token_data)
        assert token.status_code == 200, token.text
        access = token.json()["access_token"]
        with patch.object(provider, "is_member", new=AsyncMock(return_value=False)):
            denied = client.post("/mcp", headers={"Authorization": "Bearer " + access})
        assert denied.status_code == 403
        replay = client.post("/token", data=token_data)
        assert replay.status_code == 400


if __name__ == "__main__":
    run()
    print("OAuth boundary and code flow OK")
