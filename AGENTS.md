# Agent instructions — رزروچی exam

Read and follow `doc/` before changing code. Persistent rules live in `.cursor/rules/`.

## Non-negotiables

1. **مدل فقط پیشنهاد می‌دهد و رکورد نهایی را کد خودمان می‌سازد.**  
   Model JSON is a proposal only; trusted `IntakeRecord` is built only by application code (Pydantic + ID grounding).
2. Accept booking/room ids only when they literally appear as contiguous `B-xxx` / `R-xx` in the message (Persian/Arabic digits OK; spaces inside digits = not an id).
3. Implement only the six student files: `client.py`, `references.py`, `schema.py`, `intake.py`, `metrics.py`, `recommend.py`.
4. Do not edit provided infrastructure (`config`, `tokens`, `provider`, `runner`, frozen prompts, `data/`).
5. Never hand-edit `evidence/results.csv`; regenerate with `python -m src evaluate`.
6. Prompt edits only in `prompts/student_revision.txt` (small, evidence-driven).
7. Prefer deterministic rules that pass hidden cases; no hardcoding of public `dev-*` messages.
8. Keep explanations and `report.md` honest; Quera judges offline with recordings.
9. Third-party library: **only `pydantic`** (see `requirements.txt`). Prefer stdlib otherwise.

## Layout

See `doc/05-project-structure.md`: provided infra (`config` / `tokens` / `provider` / `runner`) vs six student files; `data/` read-only; only `prompts/student_revision.txt` among prompts.

When unsure, open `doc/01-how-to-complete.md`, `doc/02-grading.md`, and `doc/05-project-structure.md`.
