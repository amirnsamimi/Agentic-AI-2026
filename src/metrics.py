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

    # Labelled rows always get boolean intent/id matches. A rejected/over-budget outcome
    # cannot match the label, so both are False (not None); None is reserved for unlabelled.
    if schema_valid:
        record = outcome.record
        intent_match: bool | None = record.intent == expected.get("intent")
        id_match: bool | None = (
            record.booking_id == expected.get("booking_id")
            and record.room_id == expected.get("room_id")
        )
        predicted_positive = len(record.missing_fields) > 0
    else:
        intent_match = False
        id_match = False
        predicted_positive = False

    actual_positive = bool(expected.get("missing_fields"))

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

    # Intent/id rates over all labelled rows (rejects count as non-matches via False).
    intent_accuracy = _rate(
        sum(1 for s in labelled_scores if s.intent_match),
        labelled,
    )
    id_accuracy = _rate(
        sum(1 for s in labelled_scores if s.id_match),
        labelled,
    )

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
