# Trust rules (IDs, Pydantic, edge cases)

## Pydantic does not read Persian prose

Pydantic only validates **already-parsed JSON** against `ModelIntake` / `IntakeRecord`.

Messy text is the LLM’s job. Trust is your code’s job.

## Canonical reference shapes

| Kind | Shape | Example OK | Example reject |
|------|-------|------------|----------------|
| Booking | `B-` + 3 digits | `B-104`, `B-۱۰۴`, `b-104` | `B-1045`, `XB-605`, `B-1  0   4`, bare `502` |
| Room | `R-` + 2 digits | `R-17` | `R-173`, spaced digits, bare room numbers |

`normalize_digits` converts Persian/Arabic digits to ASCII only. **Spaces stay.** Spaced `B-1  0   4` is **not** a reference.

## Grounding (accept model id only if)

1. Message contains exactly **one** id of that type, and  
2. Canonical form of the model’s value equals that id.

Otherwise drop the id → may appear in `missing_fields`.

## Classic outcomes

| Message situation | Record behavior |
|-------------------|-----------------|
| `B-۱۰۴` present, model returns it | Keep `B-104` |
| Two bookings (`B-104` or `B-140`) | `booking_id=None`, ask clarification |
| No id, model invents `B-999` | Discard invented id |
| Model puts room id in `booking_id` | `contradictory_fields` at parse/validate path |
| Intent `other` with non-null fields | `contradictory_fields` |

## Required fields by intent

From `REQUIRED_FIELDS` in `schema.py`:

- `booking_status` → `booking_id`
- `room_rules` → `room_id`, `topic`
- `booking_policy` → `booking_id`, `topic` (ignore model `room_id`)
- `other` → none
