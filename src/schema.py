"""The model-facing schema, the validated application record and the typed outcomes.

The Literal types, the field order and the outcome classes are given. Define the two Pydantic
models below exactly as the statement describes them.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Union, get_args

from pydantic import BaseModel, ConfigDict, Field

Intent = Literal["booking_status", "room_rules", "booking_policy", "other"]
Topic = Literal["guest_access", "equipment", "access_hours"]
FieldName = Literal["booking_id", "room_id", "topic"]
RejectReason = Literal["invalid_json", "schema_invalid", "unsupported_intent", "contradictory_fields"]

INTENTS: tuple[str, ...] = get_args(Intent)
TOPICS: tuple[str, ...] = get_args(Topic)
FIELD_ORDER: tuple[str, ...] = ("booking_id", "room_id", "topic")
REQUIRED_FIELDS: dict[str, tuple[str, ...]] = {
    "booking_status": ("booking_id",),
    "room_rules": ("room_id", "topic"),
    "booking_policy": ("booking_id", "topic"),
    "other": (),
}


class ModelIntake(BaseModel):
    """Exactly what the model must return."""

    model_config = ConfigDict(extra="forbid")

    intent: Intent | None
    booking_id: str | None
    room_id: str | None
    topic: Topic | None


class IntakeRecord(BaseModel):
    """What the rest of the application trusts. Built by application code, never by the model."""

    model_config = ConfigDict(extra="forbid")

    intent: Intent | None = None
    booking_id: str | None = None
    room_id: str | None = None
    topic: Topic | None = None
    missing_fields: list[FieldName] = Field(default_factory=list)


class IntakeAccepted(BaseModel):
    kind: Literal["accepted"] = "accepted"
    record: IntakeRecord


class IntakeRejected(BaseModel):
    kind: Literal["rejected"] = "rejected"
    reason: RejectReason
    detail: str = ""


class ContextLimitExceeded(BaseModel):
    kind: Literal["context_limit"] = "context_limit"
    required_tokens: int
    limit: int


IntakeOutcome = Union[IntakeAccepted, IntakeRejected, ContextLimitExceeded]


@dataclass
class PromptBuild:
    """The messages that will be sent, and how much optional history was kept."""

    messages: list[dict]
    input_tokens: int
    kept_history: int
    dropped_history: int
