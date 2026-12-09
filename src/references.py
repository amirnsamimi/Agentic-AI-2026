"""Booking and room references: digit normalization and deterministic extraction.

A booking reference is `B-` and three digits, a room reference is `R-` and two digits. The digits
may be ASCII, Persian or Arabic-Indic, and the letter may be upper or lower case.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class References:
    booking_ids: list[str] = field(default_factory=list)
    room_ids: list[str] = field(default_factory=list)


def normalize_digits(text: str) -> str:
    """Persian and Arabic-Indic digits become ASCII digits. Nothing else changes."""
    # TODO: implement
    raise NotImplementedError


def canonical_reference(value: object) -> str | None:
    """Canonical form of a reference proposed by the model (see the statement)."""
    # TODO: implement
    raise NotImplementedError


def is_booking_id(value: str | None) -> bool:
    # TODO: implement
    raise NotImplementedError


def is_room_id(value: str | None) -> bool:
    # TODO: implement
    raise NotImplementedError


def extract_references(message: str) -> References:
    """Distinct canonical references written in the message, in order of first appearance."""
    # TODO: implement
    raise NotImplementedError
