# Project structure (structured-intake)

Repo layout (this workspace is named `Agentic-AI-2026/`; Quera calls the exercise structured-intake):

```
structured-intake
├── README.md
├── requirements.txt
├── requirements.lock
├── .env.example
├── report.md                 ← fill the 6-section template (you)
├── data/                     ← READ ONLY
│   ├── dev_messages.jsonl    ← 24 labelled dev messages
│   ├── heldout_messages.jsonl← 24 unlabelled held-out messages
│   ├── live_messages.jsonl   ← 4 live messages
│   ├── context_cases.json
│   ├── model_profiles.json
│   └── recordings/           ← frozen model answers for replay
├── prompts/
│   ├── baseline.txt          ← frozen (do not edit)
│   ├── schema_guided.txt     ← frozen (do not edit)
│   └── student_revision.txt  ← ONLY prompt you may change
├── src/
│   ├── config.py             ← provided: caps, prices, .env live settings
│   ├── tokens.py             ← provided: deterministic token estimates
│   ├── provider.py           ← provided: live + replay transports
│   ├── runner.py             ← provided: evaluate → results.csv
│   ├── __main__.py           ← provided: CLI entry
│   ├── client.py             ← YOU (step 1)
│   ├── references.py         ← YOU (step 2)
│   ├── schema.py             ← YOU (step 2)
│   ├── intake.py             ← YOU (steps 3–4)
│   ├── metrics.py            ← YOU (step 5)
│   └── recommend.py          ← YOU (step 5)
├── tests/
│   ├── test_public.py
│   ├── test_malformed.py
│   ├── malformed_outputs.json
│   ├── test_regressions.py
│   └── regression_cases.json ← add ≥2 new cases (you)
└── test/
    └── sample_test.py        ← Quera sample / smoke tests
```

Also in this workspace (ours, not from Quera zip): `doc/`, `AGENTS.md`, `.cursor/rules/`.

## Provided `src` (do not change)

| File | Role |
|------|------|
| `config.py` | Token/cost ceilings; live settings from `.env` |
| `tokens.py` | Context-budget token estimates; **same input → same count** |
| `provider.py` | Request interface: **live** gateway transport + **replay** recorded answers |
| `runner.py` / `__main__.py` | Run evaluator and write `evidence/results.csv` |

Judge uses **its own copies** of these; local edits do not change grading.

## Student `src` (implement)

| File | Step | Role |
|------|------|------|
| `client.py` | 1 | Direct model request |
| `references.py` | 2 | ID normalize / extract |
| `schema.py` | 2 | Pydantic `ModelIntake` + `IntakeRecord` |
| `intake.py` | 3–4 | Model text → typed record + context budget |
| `metrics.py` | 5 | Evaluator metrics |
| `recommend.py` | 5 | Model selection under constraints |

## Other folders

| Path | Rule |
|------|------|
| `data/` | Read only: 24+24+4 messages, context cases, profiles, recordings |
| `prompts/` | Edit **only** `student_revision.txt` |
| `tests/` | Public/malformed tests given; add regressions in `regression_cases.json` |
| `report.md` | Six-section report template — fill all, no TODO |
| `evidence/` | Created by `python -m src evaluate` (not hand-edited) |

## Message path (trust)

```
user message
    → build_prompt (system + trimmed history + user)
    → client.complete  (model suggests JSON only)
    → parse_model_output / validate_intake  (your rules)
    → IntakeRecord   (everything here was checked in code)
```

> **مدل فقط پیشنهاد می‌دهد و رکورد نهایی را کد خودمان می‌سازد.**

The model never writes the final trusted record; application rules do.
