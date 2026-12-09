# How to complete the exercise

## Setup

```bash
cd /Users/amir/Documents/invitations/Agentic-AI-2026
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Step 1 — Direct client (`client.py`)

- `build_request(messages)` → `{model, messages, max_completion_tokens}` only; preserve message order.
- Default max output `512`; override on client or per call; outside `1..512` → `ValueError`.
- `complete` posts once to `/chat/completions`; case id / prompt version in headers; **never retry**.
- Clock: `self.clock.now_ms()` **once immediately before** `post_json` and **once immediately after** — nowhere else (judge clocks advance per read). Set `latency_ms` only when `transport.mode == "live"` (1 decimal).
- Fill `ModelCall` (text, usage tokens, finish_reason, metadata).
- Cost: `$0.20` / M input + `$1.25` / M output, 8 decimal places; `None` if tokens missing.
- Non-200 → `ProviderError` `http_error`; missing `choices[0].message` → `bad_response`.

Done when: `test_step1_client_replays_a_recorded_answer` passes.

## Step 2 — References + schema

**references.py**

- Booking: `B-` + 3 digits; room: `R-` + 2 digits; letter case-insensitive; Persian/Arabic digits OK.
- Boundaries: no ASCII letter/digit immediately before; no digit immediately after (`B-1045`, `XB-605` are not refs).
- `normalize_digits`: only digit script → ASCII; **do not** strip spaces or glue `B-1  0   4`.
- `extract_references`: distinct canonical ids, first-seen order.

**schema.py (Pydantic v2)**

- `ModelIntake`: required keys `intent`, `booking_id`, `room_id`, `topic` (each may be `null`); `extra="forbid"`.
- `IntakeRecord`: same four with defaults `None` + `missing_fields` (`default_factory=list`); `extra="forbid"`.

Done when: `test_step2_record_keeps_only_verified_ids` passes.

## Step 3 — Parse + validate (`intake.py`)

`parse_model_output` never raises. First matching reject wins:

1. empty / not JSON (after one optional \`\`\`json fence) → `invalid_json`
2. JSON not an object → `schema_invalid`
3. string intent not in the four intents → `unsupported_intent`
4. fails `ModelIntake` → `schema_invalid`
5. swapped id types, or `other` with non-null other fields → `contradictory_fields`

`validate_intake`: keep model id only if message has **exactly one** id of that type and canonical forms match. Ignore room on `booking_policy`. Fill `missing_fields` from `REQUIRED_FIELDS` in `FIELD_ORDER`.

## Step 4 — Context budget

- Cap `2400` input tokens via `message_tokens` only.
- If system+user alone exceed → `ContextLimitExceeded`.
- Else keep a **suffix** of history (newest contiguous block that fits).
- `run_intake`: build → maybe skip call → one `complete` → parse → validate → `(outcome, call|None)`.

Done when: `tests/test_public.py` + malformed tests pass.

## Step 5 — Metrics + recommend

- `score_row` / `summarize` / `breakdown` with 4-decimal rates; unlabelled rows: only `schema_valid`.
- Clarification: positive = label `missing_fields` non-empty; score tp/fp/fn/tn.
- `recommend_model`: reject on cost / schema_validity / latency; among eligible maximize intent accuracy, then lower cost, then smaller `profile_id`. Frozen data should pick `nano`.

## Step 6 — Prompt revision + evidence

1. `python -m src evaluate` → writes `evidence/results.csv` (**never hand-edit**).
2. One small targeted change in `prompts/student_revision.txt` (start from schema_guided).
3. Add ≥2 new cases to `tests/regression_cases.json` (new messages, honest `expected`, `fixes` ≥5 words).
4. Fill all six `report.md` sections (≥25 words each, no TODO).
5. Optional live: `.env` + `python -m src live --prompt … --confirm` (judge does **not** call live).

## Package

```bash
python -m zipfile -c submission.zip src prompts tests evidence report.md
python -m zipfile -l submission.zip   # paths must start with src/, prompts/, …
```
