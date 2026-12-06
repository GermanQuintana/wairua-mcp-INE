"""OAuth authorization server backed by Telegram OpenID Connect."""

import base64
import hashlib
import logging
import secrets
import time
from urllib.parse import urlencode, urlsplit

import httpx
import jwt
from mcp.server.auth.provider import (
    AccessToken,
    AuthorizationCode,
    AuthorizationParams,
    AuthorizeError,
    RefreshToken,
    RegistrationError,
    TokenError,
    construct_redirect_uri,
)
from mcp.shared.auth import OAuthClientInformationFull, OAuthToken

from .store import Store

logger = logging.getLogger(__name__)


def random_token() -> str:
    return secrets.token_urlsafe(32)


def pkce_challenge(verifier: str) -> str:
    return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")


def allowed_redirect(uri: str) -> bool:
    url = urlsplit(uri)
    if url.scheme != "https" or url.username or url.password or url.port or url.fragment:
        return False
    if url.hostname == "claude.ai":
        return url.path == "/api/mcp/auth_callback"
    if url.hostname == "chatgpt.com":
        return url.path == "/connector_platform_oauth_redirect" or url.path.startswith(
            "/connector/oauth/"
        )
    return False


class TelegramJWKClient(jwt.PyJWKClient):
    """Fetch Telegram's gzip-encoded JWKS with automatic decompression."""

    def fetch_data(self):
        try:
            with httpx.Client(timeout=self.timeout, follow_redirects=False) as client:
                response = client.get(self.uri, headers=self.headers)
                response.raise_for_status()
                jwk_set = self._as_jwk_set_payload(response.json())
        except (httpx.HTTPError, ValueError) as exc:
            raise jwt.PyJWKClientConnectionError("Could not retrieve Telegram signing keys") from exc
        if self.jwk_set_cache is not None:
            self.jwk_set_cache.put(jwk_set)
        self._last_successful_fetch = time.monotonic()
        return jwk_set


class TelegramOAuthProvider:
    def __init__(
        self,
        store: Store,
        origin: str,
        telegram_client_id: str,
        telegram_client_secret: str,
        bot_token: str,
        group_id: str,
    ):
        self.store = store
        self.origin = origin.rstrip("/")
        self.resource = self.origin + "/mcp"
        self.telegram_client_id = telegram_client_id
        self.telegram_client_secret = telegram_client_secret
        self.bot_token = bot_token
        self.group_id = group_id
        self.jwks = TelegramJWKClient("https://oauth.telegram.org/.well-known/jwks.json")
        self.member_cache: dict[str, tuple[float, bool]] = {}

    async def get_client(self, client_id: str):
        payload = self.store.get_client(client_id)
        return OAuthClientInformationFull.model_validate(payload) if payload else None

    async def register_client(self, client_info: OAuthClientInformationFull):
        uris = [str(uri) for uri in client_info.redirect_uris]
        if not uris or not all(allowed_redirect(uri) for uri in uris):
            raise RegistrationError("invalid_redirect_uri", "Only ChatGPT and Claude callbacks are accepted")
        if client_info.token_endpoint_auth_method not in ("client_secret_post", "client_secret_basic"):
            raise RegistrationError("invalid_client_metadata", "A confidential client is required")
        self.store.save_client(client_info.client_id, client_info.model_dump(mode="json"))

    async def authorize(self, client: OAuthClientInformationFull, params: AuthorizationParams) -> str:
        if params.resource not in (None, self.resource, self.origin):
            raise AuthorizeError("invalid_target", "Unknown MCP resource")
        state = random_token()
        verifier = random_token()
        self.store.put(
            "pending",
            state,
            {
                "client_id": client.client_id,
                "params": params.model_dump(mode="json"),
                "telegram_verifier": verifier,
            },
            time.time() + 3600,
        )
        query = urlencode(
            {
                "client_id": self.telegram_client_id,
                "redirect_uri": self.origin + "/auth/telegram/callback",
                "response_type": "code",
                "scope": "openid profile",
                "state": state,
                "code_challenge": pkce_challenge(verifier),
                "code_challenge_method": "S256",
            }
        )
        return "https://oauth.telegram.org/auth?" + query

    async def complete_telegram_login(self, state: str, code: str) -> str:
        pending = self.store.take("pending", state)
        if pending is None:
            raise ValueError("El enlace de acceso ha caducado o ya se ha utilizado")
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.post(
                "https://oauth.telegram.org/token",
                auth=(self.telegram_client_id, self.telegram_client_secret),
                data={
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": self.origin + "/auth/telegram/callback",
                    "client_id": self.telegram_client_id,
                    "code_verifier": pending["telegram_verifier"],
                },
            )
            if response.status_code != 200:
                logger.warning("Telegram token endpoint returned HTTP %s", response.status_code)
            response.raise_for_status()
            payload = response.json()
            if "error" in payload:
                error = payload["error"]
                logger.warning("Telegram token endpoint returned OAuth error: %s", error if error in ("invalid_grant", "invalid_client", "invalid_request", "unauthorized_client") else "other")
                raise ValueError("Telegram token endpoint returned an OAuth error")
            id_token = payload["id_token"]
        key = self.jwks.get_signing_key_from_jwt(id_token)
        claims = jwt.decode(
            id_token,
            key.key,
            algorithms=["RS256"],
            audience=self.telegram_client_id,
            issuer="https://oauth.telegram.org",
        )
        # Telegram's profile `id` is the Bot API user_id used by getChatMember.
        user_id = str(int(claims["id"]))
        if not await self.is_member(user_id, use_cache=False):
            raise PermissionError("Tu cuenta de Telegram no pertenece al grupo autorizado")
        params = AuthorizationParams.model_validate(pending["params"])
        auth_code = AuthorizationCode(
            code=random_token(),
            scopes=params.scopes or ["ine:read"],
            expires_at=time.time() + 120,
            client_id=pending["client_id"],
            code_challenge=params.code_challenge,
            redirect_uri=params.redirect_uri,
            redirect_uri_provided_explicitly=params.redirect_uri_provided_explicitly,
            resource=params.resource or self.resource,
            subject=user_id,
        )
        self.store.put("code", auth_code.code, auth_code.model_dump(mode="json"), auth_code.expires_at)
        return construct_redirect_uri(
            str(auth_code.redirect_uri), code=auth_code.code, state=params.state
        )

    async def is_member(self, user_id: str, use_cache: bool = True) -> bool:
        cached = self.member_cache.get(user_id)
        if use_cache and cached and cached[0] > time.time():
            return cached[1]
        try:
            async with httpx.AsyncClient(timeout=8) as client:
                response = await client.post(
                    f"https://api.telegram.org/bot{self.bot_token}/getChatMember",
                    data={"chat_id": self.group_id, "user_id": user_id},
                )
                response.raise_for_status()
                result = response.json()["result"]
            valid = result["status"] in ("creator", "administrator", "member") or (
                result["status"] == "restricted" and result.get("is_member") is True
            )
        except (httpx.HTTPError, KeyError, ValueError):
            valid = False
        self.member_cache[user_id] = (time.time() + 30, valid)
        return valid

    async def load_authorization_code(self, client: OAuthClientInformationFull, authorization_code: str):
        payload = self.store.get("code", authorization_code)
        if not payload or payload["client_id"] != client.client_id:
            return None
        return AuthorizationCode.model_validate(payload)

    async def exchange_authorization_code(self, client: OAuthClientInformationFull, authorization_code: AuthorizationCode):
        payload = self.store.take("code", authorization_code.code)
        if not payload or payload["client_id"] != client.client_id:
            raise TokenError("invalid_grant", "Authorization code was already used")
        return self._issue(
            client.client_id, authorization_code.subject, authorization_code.scopes,
            authorization_code.resource or self.resource,
        )

    async def load_refresh_token(self, client: OAuthClientInformationFull, refresh_token: str):
        payload = self.store.get("refresh", refresh_token)
        if not payload or payload["client_id"] != client.client_id:
            return None
        return RefreshToken.model_validate({**payload, "token": refresh_token})

    async def exchange_refresh_token(self, client: OAuthClientInformationFull, refresh_token: RefreshToken, scopes: list[str]):
        payload = self.store.take("refresh", refresh_token.token)
        if not payload or payload["client_id"] != client.client_id:
            raise TokenError("invalid_grant", "Refresh token was already used")
        if not await self.is_member(payload["subject"], use_cache=False):
            raise TokenError("invalid_grant", "Telegram group membership ended")
        return self._issue(client.client_id, payload["subject"], scopes, payload["resource"])

    async def load_access_token(self, token: str):
        payload = self.store.get("access", token)
        return AccessToken.model_validate({**payload, "token": token}) if payload else None

    async def revoke_token(self, token: AccessToken | RefreshToken):
        self.store.delete("access" if isinstance(token, AccessToken) else "refresh", token.token)

    def _issue(self, client_id: str, subject: str | None, scopes: list[str], resource: str) -> OAuthToken:
        if not subject:
            raise TokenError("invalid_grant", "Missing Telegram identity")
        access = random_token()
        refresh = random_token()
        now = int(time.time())
        self.store.put(
            "access",
            access,
            AccessToken(
                token=access,
                client_id=client_id,
                scopes=scopes,
                expires_at=now + 3600,
                resource=resource,
                subject=subject,
            ).model_dump(mode="json", exclude={"token"}),
            now + 3600,
        )
        self.store.put(
            "refresh",
            refresh,
            RefreshToken(
                token=refresh,
                client_id=client_id,
                scopes=scopes,
                expires_at=now + 30 * 86400,
                resource=resource,
                subject=subject,
            ).model_dump(mode="json", exclude={"token"}),
            now + 30 * 86400,
        )
        return OAuthToken(
            access_token=access,
            token_type="Bearer",
            expires_in=3600,
            scope=" ".join(scopes),
            refresh_token=refresh,
        )
