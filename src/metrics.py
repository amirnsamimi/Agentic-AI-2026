"""Scoring functions for the replay evaluator."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class RowScore:
    case_id: str
    schema_valid: bool
    intent_match: bool | None
    id_match: bool | None
    clarification: str | None


def score_row(case_id: str, outcome, expected: dict | None) -> RowScore:
    """Compare one outcome with its label. Without a label only schema validity is known."""
    # TODO: implement
    raise NotImplementedError


def summarize(scores: list[RowScore]) -> dict:
    # TODO: implement
    raise NotImplementedError


def breakdown(scores: list[RowScore], cases: dict[str, dict], by: str) -> dict[str, dict]:
    """summarize() per value of a case attribute such as language, id_ambiguity or length."""
    # TODO: implement
    raise NotImplementedError
