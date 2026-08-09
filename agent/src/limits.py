"""Per-client daily token cap on the two agent endpoints.

Pure-ASGI middleware (not BaseHTTPMiddleware — the agent endpoints stream SSE
and must not be buffered on the response side). The small AG-UI request body
is buffered once (bounded) to attribute the run to a client: the report agent
carries client_id in shared state, the chat agent in the useAgentContext
payload. The id is stashed in usage.current_client_id so metering rows
attribute correctly, and once the day's tokens exceed DAILY_TOKEN_CAP the
request is refused with 429 before any model call happens.

Requests with no extractable client id are NOT exempt: they draw from a shared
unattributed (NULL) bucket with the same cap, so omitting or malforming the id
cannot buy unlimited spend. The id itself is client-asserted (no-auth design),
so per-client attribution is cooperative, not adversarial-proof.
"""

import asyncio
import json
import os
from datetime import datetime, time, timedelta, timezone

from . import usage

GUARDED_PATHS = ("/agent", "/report-agent")
DEFAULT_CAP = 250_000
# AG-UI run inputs are a few KB; anything huge is abuse of the buffering step.
MAX_BODY_BYTES = 1_000_000


def daily_cap() -> int:
    """DAILY_TOKEN_CAP env (input+output tokens per client per UTC day); 0 disables."""
    raw = os.environ.get("DAILY_TOKEN_CAP", "")
    try:
        return int(raw) if raw else DEFAULT_CAP
    except ValueError:
        return DEFAULT_CAP


def _is_id(value) -> bool:
    # bool is an int subclass; True must not become client 1.
    return isinstance(value, int) and not isinstance(value, bool)


def _seconds_to_utc_midnight() -> int:
    now = datetime.now(timezone.utc)
    tomorrow = datetime.combine(now.date() + timedelta(days=1), time.min, timezone.utc)
    return max(1, int((tomorrow - now).total_seconds()))


def extract_client_id(body: bytes) -> int | None:
    """Best-effort client id from an AG-UI RunAgentInput body; None if absent."""
    try:
        data = json.loads(body)
    except (ValueError, UnicodeDecodeError):
        return None
    if not isinstance(data, dict):
        return None
    state = data.get("state")
    if isinstance(state, dict) and _is_id(state.get("client_id")):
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
            if isinstance(profile, dict) and _is_id(profile.get("client_id")):
                return profile["client_id"]
    return None


async def _send_error(send, status: int, detail: str, headers: list | None = None) -> None:
    payload = json.dumps({"detail": detail}).encode()
    await send(
        {
            "type": "http.response.start",
            "status": status,
            "headers": [
                (b"content-type", b"application/json"),
                (b"content-length", str(len(payload)).encode()),
                *(headers or []),
            ],
        }
    )
    await send({"type": "http.response.body", "body": payload})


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
            if len(body) > MAX_BODY_BYTES:
                await _send_error(send, 413, "Request body too large.")
                return
            more = message.get("more_body", False)

        client_id = extract_client_id(body)
        cap = daily_cap()
        # client_id None checks the shared unattributed bucket — no free tier.
        if cap > 0 and await asyncio.to_thread(usage.tokens_today, client_id) >= cap:
            await _send_error(
                send,
                429,
                "Daily AI budget reached for this client — resets at midnight UTC.",
                headers=[(b"retry-after", str(_seconds_to_utc_midnight()).encode())],
            )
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
