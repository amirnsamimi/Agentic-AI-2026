"""From one user message to a typed intake outcome."""

from __future__ import annotations

import json
import re

from pydantic import ValidationError

from .config import MAX_INPUT_TOKENS
from .references import (
    canonical_reference,
    extract_references,
    is_booking_id,
    is_room_id,
)
from .schema import (
    FIELD_ORDER,
    INTENTS,
    REQUIRED_FIELDS,
    ContextLimitExceeded,
    IntakeAccepted,
    IntakeOutcome,
    IntakeRecord,
    IntakeRejected,
    ModelIntake,
    PromptBuild,
)
from .tokens import message_tokens

_FENCE_RE = re.compile(r"^```(?:json)?\s*\n?(.*?)\n?```\s*$", re.DOTALL | re.IGNORECASE)


def _strip_code_fence(text: str) -> str:
    stripped = text.strip()
    match = _FENCE_RE.match(stripped)
    return match.group(1).strip() if match else stripped


def parse_model_output(text: str | None) -> ModelIntake | IntakeRejected:
    """Raw model text -> ModelIntake, or a typed rejection. Never raises."""
    if text is None or not str(text).strip():
        return IntakeRejected(reason="invalid_json", detail="empty model output")

    candidate = _strip_code_fence(str(text))
    try:
        data = json.loads(candidate)
    except json.JSONDecodeError:
        return IntakeRejected(reason="invalid_json", detail="output is not JSON")

    if not isinstance(data, dict):
        return IntakeRejected(reason="schema_invalid", detail="JSON root must be an object")

    intent = data.get("intent")
    if isinstance(intent, str) and intent not in INTENTS:
        return IntakeRejected(reason="unsupported_intent", detail=f"unsupported intent {intent!r}")

    try:
        parsed = ModelIntake.model_validate(data)
    except ValidationError as exc:
        return IntakeRejected(reason="schema_invalid", detail=str(exc))

    if is_room_id(parsed.booking_id) or is_booking_id(parsed.room_id):
        return IntakeRejected(reason="contradictory_fields", detail="id fields are swapped")
    if parsed.intent == "other" and any(
        value is not None for value in (parsed.booking_id, parsed.room_id, parsed.topic)
    ):
        return IntakeRejected(reason="contradictory_fields", detail="other intent must have null fields")

    return parsed


def validate_intake(parsed: ModelIntake, message: str) -> IntakeRecord:
    """Accept only what the message itself supports, then derive missing_fields in code."""
    refs = extract_references(message)
    intent = parsed.intent
    required = REQUIRED_FIELDS.get(intent or "", ())

    booking_id: str | None = None
    if parsed.booking_id is not None:
        canon = canonical_reference(parsed.booking_id)
        if canon is not None and is_booking_id(canon) and refs.booking_ids == [canon]:
            booking_id = canon

    room_id: str | None = None
    # Room on booking_policy is ignored — room comes from the booking record later.
    if intent != "booking_policy" and parsed.room_id is not None:
        canon = canonical_reference(parsed.room_id)
        if canon is not None and is_room_id(canon) and refs.room_ids == [canon]:
            room_id = canon

    topic = parsed.topic

    if "booking_id" not in required:
        booking_id = None
    if "room_id" not in required:
        room_id = None
    if "topic" not in required:
        topic = None

    values = {"booking_id": booking_id, "room_id": room_id, "topic": topic}
    missing_fields = [name for name in FIELD_ORDER if name in required and values[name] is None]

    return IntakeRecord(
        intent=intent,
        booking_id=booking_id,
        room_id=room_id,
        topic=topic,
        missing_fields=missing_fields,
    )


def build_prompt(system_prompt: str, message: str, history: list[dict] | tuple = (),
                 max_input_tokens: int = MAX_INPUT_TOKENS) -> PromptBuild | ContextLimitExceeded:
    """System prompt + the most recent history that fits + the user message, within the budget."""
    system_msg = {"role": "system", "content": system_prompt}
    user_msg = {"role": "user", "content": message}
    history_list = list(history)

    base_messages = [system_msg, user_msg]
    base_tokens = message_tokens(base_messages)
    if base_tokens > max_input_tokens:
        return ContextLimitExceeded(required_tokens=base_tokens, limit=max_input_tokens)

    # Keep the newest contiguous suffix of history that still fits.
    kept_from = len(history_list)
    for index in range(len(history_list) - 1, -1, -1):
        candidate = [system_msg, *history_list[index:], user_msg]
        if message_tokens(candidate) <= max_input_tokens:
            kept_from = index
        else:
            break

    kept = history_list[kept_from:]
    messages = [system_msg, *kept, user_msg]
    return PromptBuild(
        messages=messages,
        input_tokens=message_tokens(messages),
        kept_history=len(kept),
        dropped_history=kept_from,
    )


def run_intake(client, system_prompt: str, message: str, *, case_id: str, prompt_version: str,
               history: list[dict] | tuple = ()) -> tuple[IntakeOutcome, object | None]:
    """Build the prompt, call the model once and turn the answer into an outcome."""
    built = build_prompt(system_prompt, message, history)
    if isinstance(built, ContextLimitExceeded):
        return built, None

    call = client.complete(
        built.messages,
        case_id=case_id,
        prompt_version=prompt_version,
    )
    parsed = parse_model_output(call.text)
    if isinstance(parsed, ModelIntake):
        return IntakeAccepted(record=validate_intake(parsed, message)), call
    return parsed, call
