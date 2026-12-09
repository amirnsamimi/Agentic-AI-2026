"""Deterministic token estimate used for the context budget. Provided: do not edit.

The real tokenizer lives at the provider. This estimate is deliberately a little pessimistic for
Persian, so a prompt that fits here also fits at the gateway.

    estimate_tokens(text)      word pieces count ceil(len / 3), each punctuation mark counts 1
    message_tokens(messages)   sum of estimate_tokens(content) + 4 per message, + 3 per request
"""

from __future__ import annotations

import re

_PIECE = re.compile(r"[\w‌]+|[^\w\s]")
MESSAGE_OVERHEAD = 4
REQUEST_OVERHEAD = 3


def estimate_tokens(text: str) -> int:
    total = 0
    for piece in _PIECE.findall(text or ""):
        total += (len(piece) + 2) // 3 if piece[0].isalnum() or piece[0] == "_" else 1
    return total


def message_tokens(messages: list[dict]) -> int:
    return sum(estimate_tokens(m.get("content", "")) + MESSAGE_OVERHEAD for m in messages) + REQUEST_OVERHEAD
