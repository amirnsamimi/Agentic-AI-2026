"""Evaluation runner. Provided: do not edit.

It drives your code (client.py, intake.py, metrics.py) over the cases and writes
evidence/results.csv. The judge calls the same functions on your code, so a results file that
your code cannot reproduce is caught.
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
from pathlib import Path

from .config import DATA, EVIDENCE, FROZEN_PROMPTS, PROMPTS, ROOT, STUDENT_PROMPT
from .provider import ReplayTransport

RESULT_COLUMNS = [
    "case_id", "split", "prompt_version", "mode", "schema_valid", "outcome",
    "intent", "booking_id", "room_id", "topic", "missing_fields",
    "intent_match", "id_match", "clarification",
    "input_tokens", "output_tokens", "latency_ms", "estimated_cost_usd",
]
SPLITS = {"dev": "dev_messages.jsonl", "heldout": "heldout_messages.jsonl", "live": "live_messages.jsonl"}
RECORDINGS = DATA / "recordings"
LIVE_LOG = EVIDENCE / "live_log.jsonl"
# Printed whenever a live batch stops early. The same wording is used by every week-1 exercise.
RETRY_GUIDANCE = (
    "Nothing is resent automatically. Rerun the same command: saved cases are not sent again.",
    "A timed-out request may already have been billed once: check your usage before retrying.",
)


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def load_cases(split: str) -> list[dict]:
    return read_jsonl(DATA / SPLITS[split])


def load_prompt(version: str) -> str:
    return (PROMPTS / f"{version}.txt").read_text(encoding="utf-8").strip()


def replay_transport() -> ReplayTransport:
    return ReplayTransport.from_files(*(RECORDINGS / f"{v}.jsonl" for v in FROZEN_PROMPTS))


def _cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        return f"{value:.8f}".rstrip("0").rstrip(".") if value else "0"
    return str(value)


def make_row(case: dict, split: str, prompt_version: str, mode: str, outcome, call, score) -> dict:
    from .schema import IntakeAccepted, IntakeRejected

    record = outcome.record if isinstance(outcome, IntakeAccepted) else None
    if isinstance(outcome, IntakeAccepted):
        label = "accepted"
    elif isinstance(outcome, IntakeRejected):
        label = f"rejected:{outcome.reason}"
    elif outcome is None:
        label = ""
    else:
        label = outcome.kind
    row = {
        "case_id": case["case_id"], "split": split, "prompt_version": prompt_version, "mode": mode,
        "schema_valid": None if outcome is None else bool(score.schema_valid),
        "outcome": label,
        "intent": record.intent if record else None,
        "booking_id": record.booking_id if record else None,
        "room_id": record.room_id if record else None,
        "topic": record.topic if record else None,
        "missing_fields": "|".join(record.missing_fields) if record else None,
        "intent_match": None if score is None else score.intent_match,
        "id_match": None if score is None else score.id_match,
        "clarification": None if score is None else score.clarification,
        "input_tokens": getattr(call, "input_tokens", None),
        "output_tokens": getattr(call, "output_tokens", None),
        "latency_ms": getattr(call, "latency_ms", None),
        "estimated_cost_usd": getattr(call, "estimated_cost_usd", None),
    }
    return {k: _cell(v) for k, v in row.items()}


def evaluate_case(client, case: dict, split: str, prompt_version: str, mode: str, prompt_text: str | None = None) -> dict:
    from .intake import run_intake
    from .metrics import score_row

    prompt_text = prompt_text if prompt_text is not None else load_prompt(prompt_version)
    outcome, call = run_intake(client, prompt_text, case["message"], case_id=case["case_id"],
                               prompt_version=prompt_version, history=case.get("history", ()))
    score = score_row(case["case_id"], outcome, case.get("expected"))
    return make_row(case, split, prompt_version, mode, outcome, call, score)


def replay_rows(transport: ReplayTransport | None = None, prompt_versions=FROZEN_PROMPTS,
                splits=("dev", "heldout")) -> list[dict]:
    from .client import DirectClient

    client = DirectClient(transport or replay_transport())
    rows = []
    for version in prompt_versions:
        prompt_text = load_prompt(version)
        for split in splits:
            for case in load_cases(split):
                rows.append(evaluate_case(client, case, split, version, "replay", prompt_text))
    return rows


def live_side_rows() -> list[dict]:
    """Rows for the four live messages: your newest matching live entry, else staff recordings, else skipped.

    A live entry is used only when its request digest equals the digest of the request your current
    code and prompt build for that case (with the model the entry was sent to). After a prompt change
    the old entries no longer match, so they are not reported as live results of the new prompt.
    """
    from .client import DirectClient
    from .intake import parse_model_output, validate_intake
    from .metrics import score_row
    from .schema import IntakeAccepted, IntakeRejected

    entries = read_jsonl(LIVE_LOG) if LIVE_LOG.exists() else []
    staff = ReplayTransport.from_files(RECORDINGS / "staff_live.jsonl")
    rows = []
    for version in ("schema_guided", STUDENT_PROMPT):
        prompt_text = load_prompt(version) if entries else None
        for case in load_cases("live"):
            entry = None
            if entries:
                messages = live_messages(case, prompt_text)
                entry = next((e for e in reversed(entries)
                              if e.get("prompt_version") == version and e.get("case_id") == case["case_id"]
                              and messages is not None
                              and e.get("request_sha256") == request_digest(messages, e.get("model", ""))), None)
            if entry is not None:
                parsed = parse_model_output(entry.get("text"))
                outcome = parsed if isinstance(parsed, IntakeRejected) else IntakeAccepted(
                    record=validate_intake(parsed, case["message"]))
                call = _LoggedCall(entry)
                rows.append(make_row(case, "live", version, "live", outcome, call,
                                     score_row(case["case_id"], outcome, case.get("expected"))))
            elif (version, case["case_id"]) in staff.recordings:
                rec = staff.recordings[(version, case["case_id"])]
                row = evaluate_case(DirectClient(staff), case, "live", version, "staff_recording")
                row["latency_ms"] = _cell(rec.get("latency_ms"))
                rows.append(row)
            else:
                rows.append(make_row(case, "live", version, "skipped", None, None, None))
    return rows


class _LoggedCall:
    def __init__(self, entry: dict):
        self.input_tokens = entry.get("input_tokens")
        self.output_tokens = entry.get("output_tokens")
        self.latency_ms = entry.get("latency_ms")
        self.estimated_cost_usd = entry.get("estimated_cost_usd")


def write_results(rows: list[dict], path: Path = EVIDENCE / "results.csv") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=RESULT_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return path


def request_digest(messages: list[dict], model: str) -> str:
    """sha256 of what one live request sends: the model name and the messages (role and content)."""
    body = {"model": model, "messages": [{"role": m["role"], "content": m["content"]} for m in messages]}
    text = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def live_messages(case: dict, prompt_text: str) -> list[dict] | None:
    """The messages your build_prompt makes for a live case, or None when it is over the context limit."""
    from .intake import build_prompt

    return getattr(build_prompt(prompt_text, case["message"]), "messages", None)


def append_jsonl(path: Path, entry: dict) -> None:
    """Append one JSON line and push it to disk at once, so a later failure cannot lose it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def run_live(prompt_version: str, confirm: bool, transport=None) -> dict:
    """Send the live messages that are not recorded yet for this prompt and model. Needs --confirm.

    Every successful answer is appended to evidence/live_log.jsonl at once. A case counts as recorded
    when an entry has the same prompt version, case id and request digest (model + messages), so a
    changed prompt or model is sent again. The first call that fails stops the batch: nothing is
    retried automatically, and the next run of the same command sends only the cases still missing.
    """
    from .client import DirectClient
    from .config import COHORT_MODEL, gateway_settings
    from .provider import HttpTransport

    try:
        settings = gateway_settings()
    except RuntimeError as exc:
        if confirm:
            raise
        settings, missing = None, str(exc)
    model = settings.model if settings else COHORT_MODEL
    prompt_text = load_prompt(prompt_version)
    entries = read_jsonl(LIVE_LOG) if LIVE_LOG.exists() else []
    plan = []
    for case in load_cases("live"):
        messages = live_messages(case, prompt_text)
        digest = request_digest(messages, model) if messages is not None else None
        done = digest is not None and any(
            e.get("prompt_version") == prompt_version and e.get("case_id") == case["case_id"]
            and e.get("request_sha256") == digest for e in entries)
        plan.append((case, messages, digest, done))
    todo = [(case, messages, digest) for case, messages, digest, done in plan if messages is not None and not done]
    recorded = sum(1 for *_, done in plan if done)
    print(f"live check: prompt {prompt_version}, model {model}, {len(plan)} cases")
    if settings is None:
        print(f"note: {missing}")
    for case, messages, _, _ in plan:
        if messages is None:
            print(f"  {case['case_id']}: over the context limit, never sent")
    print(f"{recorded} already recorded, {len(todo)} to send" + (": " + ", ".join(c["case_id"] for c, _, _ in todo)
                                                               if todo else ""))
    summary = {"sent": [], "failed": None, "saved": recorded, "total": len(plan)}
    if not todo:
        print("nothing to send.")
        return summary
    if not confirm:
        print("nothing sent. Add --confirm to send them.")
        return summary
    client = DirectClient(transport if transport is not None else HttpTransport(settings), model=settings.model)
    log_name = LIVE_LOG.relative_to(ROOT).as_posix()
    for case, messages, digest in todo:
        try:
            call = client.complete(messages, case_id=case["case_id"], prompt_version=prompt_version)
        except Exception as exc:  # noqa: BLE001  (timeout, HTTP or provider error: stop the batch here)
            summary["failed"] = case["case_id"]
            print(f"stopped at {case['case_id']}: {getattr(exc, 'kind', type(exc).__name__)}: {exc}")
            print(f"saved: {summary['saved']} of {len(plan)} cases in {log_name}")
            for line in RETRY_GUIDANCE:
                print(line)
            return summary
        append_jsonl(LIVE_LOG, {
            "case_id": case["case_id"], "prompt_version": prompt_version, "mode": "live", "model": settings.model,
            "request_sha256": digest, "text": call.text, "request_id": call.request_id,
            "input_tokens": call.input_tokens, "output_tokens": call.output_tokens, "latency_ms": call.latency_ms,
            "estimated_cost_usd": call.estimated_cost_usd})
        summary["sent"].append(case["case_id"])
        summary["saved"] += 1
        latency = "n/a" if call.latency_ms is None else f"{call.latency_ms:.1f}"
        print(f"  {case['case_id']}: saved ({_fmt(call.input_tokens)} in / {_fmt(call.output_tokens)} out, {latency} ms)")
    print(f"saved: {summary['saved']} of {len(plan)} cases in {log_name}")
    return summary


def _fmt(value) -> str:
    return "n/a" if value is None else (f"{value:.2f}" if isinstance(value, float) else str(value))


def summary_markdown(rows: list[dict]) -> str:
    """Markdown tables for the report: dev metrics per prompt and the error breakdown."""
    from .metrics import RowScore, breakdown, summarize

    cases = {c["case_id"]: c for c in load_cases("dev")}
    lines = ["| prompt | n | schema validity | intent | ids | clarification P | clarification R |",
             "| :-: | :-: | :-: | :-: | :-: | :-: | :-: |"]
    per_prompt: dict[str, list[RowScore]] = {}
    for row in rows:
        if row["split"] != "dev" or row["mode"] != "replay":
            continue
        per_prompt.setdefault(row["prompt_version"], []).append(RowScore(
            row["case_id"], row["schema_valid"] == "true", row["intent_match"] == "true",
            row["id_match"] == "true", row["clarification"] or None))
    for version, scores in per_prompt.items():
        s = summarize(scores)
        lines.append(f"| {version} | {s['n']} | {_fmt(s['schema_validity'])} | {_fmt(s['intent_accuracy'])} | "
                     f"{_fmt(s['id_accuracy'])} | {_fmt(s['clarification_precision'])} | {_fmt(s['clarification_recall'])} |")
    for by in ("language", "id_ambiguity", "length"):
        lines += ["", f"by {by}", "", "| prompt | slice | n | schema validity | intent | ids |", "| :-: | :-: | :-: | :-: | :-: | :-: |"]
        for version, scores in per_prompt.items():
            for key, s in breakdown(scores, cases, by).items():
                lines.append(f"| {version} | {key} | {s['n']} | {_fmt(s['schema_validity'])} | "
                             f"{_fmt(s['intent_accuracy'])} | {_fmt(s['id_accuracy'])} |")
    lines += ["", "dev errors", "", "| prompt | case | outcome | got intent | expected intent | ids | clarification |",
              "| :-: | :-: | :-: | :-: | :-: | :-: | :-: |"]
    for row in rows:
        if row["split"] == "dev" and row["mode"] == "replay" and (
                row["intent_match"] != "true" or row["id_match"] != "true" or row["clarification"] in ("fp", "fn")):
            want = cases[row["case_id"]]["expected"]["intent"]
            lines.append(f"| {row['prompt_version']} | {row['case_id']} | {row['outcome']} | {row['intent'] or '-'} | "
                         f"{want} | {row['id_match']} | {row['clarification']} |")
    return "\n".join(lines)
