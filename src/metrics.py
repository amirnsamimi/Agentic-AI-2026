"""Scoring functions for the replay evaluator."""

from __future__ import annotations

from dataclasses import dataclass

from .schema import IntakeAccepted


@dataclass
class RowScore:
    case_id: str
    schema_valid: bool
    intent_match: bool | None
    id_match: bool | None
    clarification: str | None


def score_row(case_id: str, outcome, expected: dict | None) -> RowScore:
    """Compare one outcome with its label. Without a label only schema validity is known."""
    schema_valid = isinstance(outcome, IntakeAccepted)

    if expected is None:
        return RowScore(case_id, schema_valid, None, None, None)

    intent_match: bool | None = None
    id_match: bool | None = None
    if schema_valid:
        record = outcome.record
        intent_match = record.intent == expected.get("intent")
        id_match = (
            record.booking_id == expected.get("booking_id")
            and record.room_id == expected.get("room_id")
        )
        predicted_positive = bool(record.missing_fields)
    else:
        predicted_positive = False

    expected_missing = expected.get("missing_fields") or []
    actual_positive = bool(expected_missing)

    if predicted_positive and actual_positive:
        clarification = "tp"
    elif predicted_positive and not actual_positive:
        clarification = "fp"
    elif not predicted_positive and actual_positive:
        clarification = "fn"
    else:
        clarification = "tn"

    return RowScore(case_id, schema_valid, intent_match, id_match, clarification)


def _rate(numerator: int, denominator: int) -> float | None:
    if denominator == 0:
        return None
    return round(numerator / denominator, 4)


def summarize(scores: list[RowScore]) -> dict:
    n = len(scores)
    labelled_scores = [s for s in scores if s.clarification is not None]
    labelled = len(labelled_scores)

    schema_validity = _rate(sum(1 for s in scores if s.schema_valid), n)

    intent_known = [s for s in labelled_scores if s.intent_match is not None]
    id_known = [s for s in labelled_scores if s.id_match is not None]
    intent_accuracy = _rate(sum(1 for s in intent_known if s.intent_match), len(intent_known))
    id_accuracy = _rate(sum(1 for s in id_known if s.id_match), len(id_known))

    tp = sum(1 for s in labelled_scores if s.clarification == "tp")
    fp = sum(1 for s in labelled_scores if s.clarification == "fp")
    fn = sum(1 for s in labelled_scores if s.clarification == "fn")
    clarification_precision = _rate(tp, tp + fp)
    clarification_recall = _rate(tp, tp + fn)

    return {
        "n": n,
        "labelled": labelled,
        "schema_validity": schema_validity,
        "intent_accuracy": intent_accuracy,
        "id_accuracy": id_accuracy,
        "clarification_precision": clarification_precision,
        "clarification_recall": clarification_recall,
    }


def breakdown(scores: list[RowScore], cases: dict[str, dict], by: str) -> dict[str, dict]:
    """summarize() per value of a case attribute such as language, id_ambiguity or length."""
    groups: dict[str, list[RowScore]] = {}
    for score in scores:
        case = cases.get(score.case_id, {})
        key = case.get(by)
        bucket = "" if key is None else str(key)
        groups.setdefault(bucket, []).append(score)
    return {key: summarize(groups[key]) for key in sorted(groups)}
