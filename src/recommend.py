"""Pick a model from the frozen profiles under the course constraints."""

from __future__ import annotations


def worst_case_cost(profile: dict, constraints: dict) -> float:
    """Worst-case USD for one attempt at the constraint token ceilings."""
    cost = (
        constraints["max_input_tokens"] * profile["input_usd_per_million"]
        + constraints["max_output_tokens"] * profile["output_usd_per_million"]
    ) / 1_000_000
    return round(cost, 8)


def _rejection_reasons(profile: dict, constraints: dict) -> list[str]:
    reasons: list[str] = []
    if worst_case_cost(profile, constraints) > constraints["max_cost_per_attempt_usd"]:
        reasons.append("cost")
    if profile["schema_validity"] < constraints["min_schema_validity"]:
        reasons.append("schema_validity")
    if profile["p95_latency_ms"] > constraints["max_p95_latency_ms"]:
        reasons.append("latency")
    return reasons


def _rank_key(profile: dict, constraints: dict) -> tuple:
    """Lower is better: higher intent, then lower cost, then smaller profile_id."""
    return (
        -profile["intent_accuracy"],
        worst_case_cost(profile, constraints),
        profile["profile_id"],
    )


def recommend_model(profiles: list[dict], constraints: dict) -> dict:
    """Pick a profile under cost / schema / latency gates.

    Return shape:
      {
        "profile_id": <chosen id or None>,
        "eligible": [<profile_id>, ...],   # best-first by the ranking rules
        "rejected": {<profile_id>: [<reason>, ...], ...},
      }
    """
    eligible: list[dict] = []
    rejected: dict[str, list[str]] = {}

    for profile in profiles:
        reasons = _rejection_reasons(profile, constraints)
        if reasons:
            rejected[profile["profile_id"]] = list(reasons)
        else:
            eligible.append(profile)

    if not eligible:
        return {
            "profile_id": None,
            "eligible": [],
            "rejected": rejected,
        }

    eligible.sort(key=lambda p: _rank_key(p, constraints))
    return {
        "profile_id": eligible[0]["profile_id"],
        "eligible": [p["profile_id"] for p in eligible],
        "rejected": rejected,
    }
