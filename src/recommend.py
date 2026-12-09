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


def recommend_model(profiles: list[dict], constraints: dict) -> dict:
    """Pick a profile under cost / schema / latency gates.

    Return shape:
      {
        "profile_id": <chosen id or None>,
        "eligible": [<profile_id>, ...],
        "rejected": {<profile_id>: [<reason>, ...], ...},
      }
    """
    eligible: list[dict] = []
    rejected: dict[str, list[str]] = {}

    for profile in profiles:
        reasons = _rejection_reasons(profile, constraints)
        profile_id = profile["profile_id"]
        if reasons:
            rejected[profile_id] = reasons
        else:
            eligible.append(profile)

    if not eligible:
        return {
            "profile_id": None,
            "eligible": [],
            "rejected": rejected,
        }

    chosen = min(
        eligible,
        key=lambda p: (
            -p["intent_accuracy"],
            worst_case_cost(p, constraints),
            p["profile_id"],
        ),
    )
    return {
        "profile_id": chosen["profile_id"],
        "eligible": [p["profile_id"] for p in eligible],
        "rejected": rejected,
    }
