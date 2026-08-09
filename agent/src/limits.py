"""Per-client daily token cap on the two agent endpoints.

Pure-ASGI middleware (not BaseHTTPMiddleware — the agent endpoints stream SSE
and must not be buffered on the response side). The small AG-UI request body
is buffered once to attribute the run to a client: the report agent carries
client_id in shared state, the chat agent in the useAgentContext payload.
The id is stashed in usage.current_client_id so metering rows attribute
correctly, and once the client's tokens today exceed DAILY_TOKEN_CAP the
request is refused with 429 before any model call happens.
"""

import json
import os

from . import usage

GUARDED_PATHS = ("/agent", "/report-agent")
DEFAULT_CAP = 250_000


def daily_cap() -> int:
    """DAILY_TOKEN_CAP env (input+output tokens per client per UTC day); 0 disables."""
    raw = os.environ.get("DAILY_TOKEN_CAP", "")
    try:
        return int(raw) if raw else DEFAULT_CAP
    except ValueError:
        return DEFAULT_CAP


def extract_client_id(body: bytes) -> int | None:
    """Best-effort client id from an AG-UI RunAgentInput body; None if absent."""
    try:
        data = json.loads(body)
    except (ValueError, UnicodeDecodeError):
        return None
    if not isinstance(data, dict):
        return None
    state = data.get("state")
    if isinstance(state, dict) and isinstance(state.get("client_id"), int):
        return state["client_id"]
    for item in data.get("context") or []:
        if not isinstance(item, dict):
            continue
        value = item.get("value")
        if isinstance(value, str):
            try:
                value = json.loads(value)
            except ValueError:
                continue
        if isinstance(value, dict):
            profile = value.get("profile")
            if isinstance(profile, dict) and isinstance(profile.get("client_id"), int):
                return profile["client_id"]
    return None


class DailyCapMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if (
            scope["type"] != "http"
            or scope["path"] not in GUARDED_PATHS
            or scope["method"] != "POST"
        ):
            await self.app(scope, receive, send)
            return

        body = b""
        more = True
        while more:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body += message.get("body", b"")
            more = message.get("more_body", False)

        client_id = extract_client_id(body)
        cap = daily_cap()
        if cap > 0 and client_id is not None and usage.tokens_today(client_id) >= cap:
            payload = json.dumps(
                {"detail": "Daily AI budget reached for this client — resets at midnight UTC."}
            ).encode()
            await send(
                {
                    "type": "http.response.start",
                    "status": 429,
                    "headers": [
                        (b"content-type", b"application/json"),
                        (b"content-length", str(len(payload)).encode()),
                    ],
                }
            )
            await send({"type": "http.response.body", "body": payload})
            return

        replayed = False

        async def replay():
            nonlocal replayed
            if not replayed:
                replayed = True
                return {"type": "http.request", "body": body, "more_body": False}
            return await receive()

        token = usage.current_client_id.set(client_id)
        try:
            await self.app(scope, replay, send)
        finally:
            usage.current_client_id.reset(token)
