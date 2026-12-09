"""The direct API request path: one chat request, one typed call record, no retries."""

from __future__ import annotations

from dataclasses import dataclass

from .config import COHORT_MODEL, INPUT_USD_PER_MILLION, MAX_OUTPUT_TOKENS, OUTPUT_USD_PER_MILLION
from .provider import CASE_HEADER, PROMPT_HEADER, Clock, MonotonicClock, ProviderError, Transport

CHAT_PATH = "/chat/completions"


@dataclass
class ModelCall:
    text: str | None
    request_id: str | None
    model: str
    case_id: str
    prompt_version: str
    mode: str
    max_output_tokens: int
    input_tokens: int | None
    output_tokens: int | None
    latency_ms: float | None
    finish_reason: str | None

    @property
    def estimated_cost_usd(self) -> float | None:
        if self.input_tokens is None or self.output_tokens is None:
            return None
        cost = (
            self.input_tokens / 1_000_000 * INPUT_USD_PER_MILLION
            + self.output_tokens / 1_000_000 * OUTPUT_USD_PER_MILLION
        )
        return round(cost, 8)


class DirectClient:
    def __init__(self, transport: Transport, model: str = COHORT_MODEL, *,
                 max_output_tokens: int = MAX_OUTPUT_TOKENS, clock: Clock | None = None):
        self.transport = transport
        self.model = model
        self.max_output_tokens = max_output_tokens
        self.clock = clock or MonotonicClock()

    def build_request(self, messages: list[dict], max_output_tokens: int | None = None) -> dict:
        limit = self.max_output_tokens if max_output_tokens is None else max_output_tokens
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= MAX_OUTPUT_TOKENS:
            raise ValueError(f"max_output_tokens must be an integer between 1 and {MAX_OUTPUT_TOKENS}")
        cleaned = [{"role": m["role"], "content": m["content"]} for m in messages]
        return {
            "model": self.model,
            "messages": cleaned,
            "max_completion_tokens": limit,
        }

    def complete(self, messages: list[dict], *, case_id: str, prompt_version: str,
                 max_output_tokens: int | None = None) -> ModelCall:
        payload = self.build_request(messages, max_output_tokens=max_output_tokens)
        headers = {
            CASE_HEADER: case_id,
            PROMPT_HEADER: prompt_version,
        }

        # Judge clocks advance on every now_ms() read — only touch the clock here.
        started = self.clock.now_ms()
        response = self.transport.post_json(CHAT_PATH, payload, headers)
        ended = self.clock.now_ms()
        latency_ms = (
            round(ended - started, 1)
            if getattr(self.transport, "mode", None) == "live"
            else None
        )

        if response.status != 200:
            raise ProviderError(
                "http_error",
                f"gateway returned HTTP {response.status}",
                status=response.status,
            )

        body = response.body
        choices = body.get("choices")
        message = None
        if isinstance(choices, list) and choices:
            first = choices[0]
            if isinstance(first, dict):
                message = first.get("message")
        if not isinstance(message, dict):
            raise ProviderError("bad_response", "response is missing choices[0].message")

        content = message.get("content")
        text = content if isinstance(content, str) else None

        usage = body.get("usage") if isinstance(body.get("usage"), dict) else {}
        input_tokens = usage.get("prompt_tokens")
        output_tokens = usage.get("completion_tokens")
        if not isinstance(input_tokens, int) or isinstance(input_tokens, bool):
            input_tokens = None
        if not isinstance(output_tokens, int) or isinstance(output_tokens, bool):
            output_tokens = None

        finish_reason = None
        if isinstance(choices[0], dict):
            finish_reason = choices[0].get("finish_reason")
        if finish_reason is not None and not isinstance(finish_reason, str):
            finish_reason = None

        request_id = body.get("id")
        if request_id is not None and not isinstance(request_id, str):
            request_id = None

        model = body.get("model")
        if not isinstance(model, str):
            model = self.model

        return ModelCall(
            text=text,
            request_id=request_id,
            model=model,
            case_id=case_id,
            prompt_version=prompt_version,
            mode=getattr(self.transport, "mode", "replay"),
            max_output_tokens=payload["max_completion_tokens"],
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms,
            finish_reason=finish_reason,
        )
