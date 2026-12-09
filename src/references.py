"""Booking and room references: digit normalization and deterministic extraction.

A booking reference is `B-` and three digits, a room reference is `R-` and two digits. The digits
may be ASCII, Persian or Arabic-Indic, and the letter may be upper or lower case.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# Persian (U+06F0–U+06F9) and Arabic-Indic (U+0660–U+0669) digits → ASCII.
_DIGIT_MAP = str.maketrans({
    "۰": "0", "۱": "1", "۲": "2", "۳": "3", "۴": "4",
    "۵": "5", "۶": "6", "۷": "7", "۸": "8", "۹": "9",
    "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4",
    "٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9",
})

_ANY_DIGIT = r"0-9\u06F0-\u06F9\u0660-\u0669"
# Before: no ASCII letter/digit. After: no digit of any script.
_BOOKING_RE = re.compile(
    rf"(?<![A-Za-z0-9])([Bb]-[{_ANY_DIGIT}]{{3}})(?![{_ANY_DIGIT}])"
)
_ROOM_RE = re.compile(
    rf"(?<![A-Za-z0-9])([Rr]-[{_ANY_DIGIT}]{{2}})(?![{_ANY_DIGIT}])"
)
_BOOKING_CANON_RE = re.compile(r"^B-\d{3}$")
_ROOM_CANON_RE = re.compile(r"^R-\d{2}$")


@dataclass
class References:
    booking_ids: list[str] = field(default_factory=list)
    room_ids: list[str] = field(default_factory=list)


def normalize_digits(text: str) -> str:
    """Persian and Arabic-Indic digits become ASCII digits. Nothing else changes."""
    return text.translate(_DIGIT_MAP)


def canonical_reference(value: object) -> str | None:
    """Canonical form of a reference proposed by the model (see the statement)."""
    if not isinstance(value, str):
        return None
    cleaned = normalize_digits(value.strip()).upper()
    return cleaned or None


def is_booking_id(value: str | None) -> bool:
    canon = canonical_reference(value) if value is not None else None
    return canon is not None and _BOOKING_CANON_RE.fullmatch(canon) is not None


def is_room_id(value: str | None) -> bool:
    canon = canonical_reference(value) if value is not None else None
    return canon is not None and _ROOM_CANON_RE.fullmatch(canon) is not None


def extract_references(message: str) -> References:
    """Distinct canonical references written in the message, in order of first appearance."""
    hits: list[tuple[int, str, str]] = []
    for match in _BOOKING_RE.finditer(message):
        canon = canonical_reference(match.group(1))
        if canon is not None and _BOOKING_CANON_RE.fullmatch(canon):
            hits.append((match.start(), "booking", canon))
    for match in _ROOM_RE.finditer(message):
        canon = canonical_reference(match.group(1))
        if canon is not None and _ROOM_CANON_RE.fullmatch(canon):
            hits.append((match.start(), "room", canon))
    hits.sort(key=lambda item: item[0])

    booking_ids: list[str] = []
    room_ids: list[str] = []
    seen_booking: set[str] = set()
    seen_room: set[str] = set()
    for _, kind, canon in hits:
        if kind == "booking":
            if canon not in seen_booking:
                seen_booking.add(canon)
                booking_ids.append(canon)
        elif canon not in seen_room:
            seen_room.add(canon)
            room_ids.append(canon)
    return References(booking_ids=booking_ids, room_ids=room_ids)
