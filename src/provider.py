"""Provider adapter: one small interface for sending a chat request. Provided: do not edit.

    transport.post_json(path, payload, headers) -> TransportResponse(status, body)

Two transports implement it:

    HttpTransport    live mode. POSTs JSON to the course gateway (an OpenAI-compatible
                     `/chat/completions` endpoint) with the standard library. No retries.
    ReplayTransport  replay mode. Answers from recorded staff responses, keyed by the
                     `X-Course-Case-Id` and `X-Course-Prompt-Version` headers. It checks the
                     request the way the gateway would and records every request it receives
                     (a request spy), so tests can see exactly what the client sent.

Both return the HTTP status and the decoded JSON body. Turning that into a result (or a
ProviderError) is the client's job, in src/client.py.
"""

from __future__ import annotations

import hashlib
import json
import socket
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from .config import COHORT_MODEL, MAX_OUTPUT_TOKENS, GatewaySettings

CASE_HEADER = "X-Course-Case-Id"
PROMPT_HEADER = "X-Course-Prompt-Version"


class ProviderError(Exception):
    """A failed model call. `kind` is one of: http_error, timeout, connection, bad_response, replay_miss."""

    def __init__(self, kind: str, message: str, status: int | None = None):
        super().__init__(message)
        self.kind = kind
        self.status = status


@dataclass
class TransportResponse:
    status: int
    body: dict


class Transport(Protocol):
    mode: str

    def post_json(self, path: str, payload: dict, headers: dict[str, str]) -> TransportResponse: ...


class Clock(Protocol):
    def now_ms(self) -> float: ...


class MonotonicClock:
    def now_ms(self) -> float:
        return time.perf_counter() * 1000.0


@dataclass
class StepClock:
    """A deterministic clock for tests: every reading advances by `step_ms`."""

    start_ms: float = 0.0
    step_ms: float = 250.0
    readings: int = 0

    def now_ms(self) -> float:
        value = self.start_ms + self.readings * self.step_ms
        self.readings += 1
        return value


class HttpTransport:
    mode = "live"

    def __init__(self, settings: GatewaySettings, timeout_s: float = 30.0):
        self.settings = settings
        self.timeout_s = timeout_s

    def post_json(self, path: str, payload: dict, headers: dict[str, str]) -> TransportResponse:
        url = self.settings.base_url + path
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(url, data=data, method="POST", headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.settings.api_key}",
            **headers,
        })
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_s) as response:
                return TransportResponse(response.status, _decode(response.read()))
        except urllib.error.HTTPError as exc:
            return TransportResponse(exc.code, _decode(exc.read()))
        except (TimeoutError, socket.timeout) as exc:
            raise ProviderError("timeout", f"no answer from the gateway in {self.timeout_s:g}s") from exc
        except urllib.error.URLError as exc:
            raise ProviderError("connection", f"cannot reach the gateway: {exc.reason}") from exc


def _decode(raw: bytes) -> dict:
    try:
        value = json.loads(raw.decode("utf-8") or "{}")
    except (UnicodeDecodeError, json.JSONDecodeError):
        return {"error": {"message": "non-JSON response body"}}
    return value if isinstance(value, dict) else {"error": {"message": "unexpected response body"}}


def prompt_digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass
class ReplayTransport:
    """Recorded responses keyed by (prompt_version, case_id)."""

    recordings: dict[tuple[str, str], dict]
    requests: list[dict] = field(default_factory=list)
    mode: str = "replay"

    @classmethod
    def from_files(cls, *paths: str | Path) -> "ReplayTransport":
        recordings: dict[tuple[str, str], dict] = {}
        for path in paths:
            for line in Path(path).read_text(encoding="utf-8").splitlines():
                if line.strip():
                    row = json.loads(line)
                    recordings[(row["prompt_version"], row["case_id"])] = row
        return cls(recordings)

    def post_json(self, path: str, payload: dict, headers: dict[str, str]) -> TransportResponse:
        self.requests.append({"path": path, "payload": payload, "headers": dict(headers)})
        problem = _check_request(path, payload)
        if problem:
            return TransportResponse(400, {"error": {"type": "invalid_request", "message": problem}})
        key = (headers.get(PROMPT_HEADER, ""), headers.get(CASE_HEADER, ""))
        row = self.recordings.get(key)
        if row is None:
            raise ProviderError("replay_miss", f"no recording for prompt {key[0]!r} and case {key[1]!r}")
        messages = payload["messages"]
        if prompt_digest(messages[0]["content"]) != row["prompt_sha256"]:
            return TransportResponse(409, {"error": {"type": "replay_mismatch",
                                                     "message": "system prompt differs from the recorded one"}})
        if messages[-1]["content"] != row["message"]:
            return TransportResponse(409, {"error": {"type": "replay_mismatch",
                                                     "message": "user message differs from the recorded one"}})
        return TransportResponse(200, row["response"])


def _check_request(path: str, payload: dict) -> str | None:
    if path != "/chat/completions":
        return f"unknown path {path}"
    if payload.get("model") != COHORT_MODEL:
        return f"model must be {COHORT_MODEL}"
    messages = payload.get("messages")
    if not isinstance(messages, list) or len(messages) < 2:
        return "messages must hold a system message and a user message"
    if messages[0].get("role") != "system" or messages[-1].get("role") != "user":
        return "the first message must be the system prompt and the last one the user message"
    if any(not isinstance(m.get("content"), str) for m in messages):
        return "every message needs string content"
    limit = payload.get("max_completion_tokens")
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= MAX_OUTPUT_TOKENS:
        return f"max_completion_tokens must be an integer between 1 and {MAX_OUTPUT_TOKENS}"
    if "max_tokens" in payload:
        return "use max_completion_tokens, not max_tokens"
    return None
