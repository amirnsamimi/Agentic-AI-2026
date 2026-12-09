# Code guidelines & libraries

## Rule #1 (never drop this)

> **مدل فقط پیشنهاد می‌دهد و رکورد نهایی را کد خودمان می‌سازد.**

Anything the LLM returns is a **proposal**. The trusted record is assembled only in our code (`parse_model_output` → `validate_intake` → `IntakeRecord`).

## Libraries

### Declared third-party (`requirements.txt`)

| Package | Version | Where used | Why |
|---------|---------|------------|-----|
| **pydantic** | 2.14.3 | `schema.py` (`BaseModel`, later `ConfigDict` / `Field`) | Typed validation of model JSON and app records |

Lockfile also pulls pydantic’s own deps (`pydantic-core`, `annotated-types`, `typing-extensions`, `typing-inspection`). You do not import those directly for the exercise.

### Not used (and not needed)

No OpenAI SDK, LangChain, httpx, requests, pandas, etc. Live HTTP is already in provided `provider.py` via **stdlib** `urllib`.

### Stdlib you will touch

| Module | Typical use |
|--------|-------------|
| `json` | Parse model text |
| `re` | ID extraction in `references.py` |
| `dataclasses` | `ModelCall`, `References`, `RowScore`, … |
| `typing` / `Literal` | Intents, topics, reject reasons |
| `time` (via injected clock) | Live latency in `client.py` |

## Coding norms for this exam

1. **Deterministic rules** over clever NLP — hidden cases share rules, not public strings.
2. **Never raise** from `parse_model_output`; return typed `IntakeRejected`.
3. **One request, no retries** in `DirectClient.complete`.
4. **Do not invent deps** — if something feels missing, implement with stdlib + pydantic.
5. Match reject/accept semantics in `doc/03-trust-rules.md` and public tests exactly.
