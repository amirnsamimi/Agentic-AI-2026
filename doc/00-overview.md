# Overview

## Goal

Campus booking desk («پردیس کندو») gets messy messages (FA/EN, with or without ids). «رزروچی» must answer, but a trial build once **invented** a booking id and answered about someone else’s reservation.

This exercise builds a layer that **only believes what is literally in the user message**.

## Trust boundary (rule #1)

> **مدل فقط پیشنهاد می‌دهد و رکورد نهایی را کد خودمان می‌سازد.**

```
free text → LLM suggests JSON → Pydantic checks shape → code grounds IDs → IntakeRecord
```

- The model **proposes** JSON only.
- **Your code** builds the trusted `IntakeRecord`.
- Invented ids, multi-id ambiguity, and malformed output must never become trusted fields.

## Repo map

Full tree (provided vs you): [05-project-structure.md](05-project-structure.md).

**You implement:** `client.py`, `references.py`, `schema.py`, `intake.py`, `metrics.py`, `recommend.py`, plus `student_revision.txt`, regressions, `report.md`, and generated `results.csv`.

**Do not edit:** `config.py`, `tokens.py`, `provider.py`, `runner.py`, `__main__.py`, frozen prompts, `data/`.
