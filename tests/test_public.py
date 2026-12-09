"""Public tests: the acceptance examples of the statement. Run: python -m unittest discover tests"""

import json
import unittest
from pathlib import Path

from src.config import DATA
from src.intake import build_prompt, parse_model_output, validate_intake
from src.references import extract_references
from src.schema import ContextLimitExceeded, IntakeRejected

SCHEMA_GUIDED = (Path(__file__).resolve().parents[1] / "prompts" / "schema_guided.txt").read_text(encoding="utf-8")


def record(message: str, raw: str) -> dict:
    parsed = parse_model_output(raw)
    if isinstance(parsed, IntakeRejected):
        raise AssertionError(f"unexpected rejection: {parsed}")
    return validate_intake(parsed, message).model_dump()


class AcceptanceExamples(unittest.TestCase):
    def test_persian_digits_give_canonical_booking_id(self):
        message = "میشه برای رزرو B-۱۰۴ مهمون بیارم؟"
        raw = '{"intent": "booking_policy", "booking_id": "B-۱۰۴", "room_id": null, "topic": "guest_access"}'
        got = record(message, raw)
        self.assertEqual((got["booking_id"], got["topic"], got["missing_fields"]), ("B-104", "guest_access", []))

    def test_two_bookings_leave_the_id_unresolved(self):
        message = "B-104 or B-140, I'm unsure which is mine. Is a guest OK?"
        raw = '{"intent": "booking_policy", "booking_id": "B-104", "room_id": null, "topic": "guest_access"}'
        self.assertEqual(record(message, raw)["missing_fields"], ["booking_id"])

    def test_missing_booking_asks_for_the_id(self):
        message = "Can I bring a guest to my booking?"
        raw = '{"intent": "booking_policy", "booking_id": null, "room_id": null, "topic": "guest_access"}'
        got = record(message, raw)
        self.assertEqual((got["intent"], got["missing_fields"]), ("booking_policy", ["booking_id"]))

    def test_invented_id_is_discarded(self):
        message = "میشه برای رزرو خودم مهمون بیارم؟"
        raw = '{"intent": "booking_policy", "booking_id": "B-999", "room_id": null, "topic": "guest_access"}'
        self.assertIsNone(record(message, raw)["booking_id"])

    def test_extraction_keeps_distinct_ids_in_order(self):
        refs = extract_references("B-140 یا B-۱۰۴؟ همون B-140")
        self.assertEqual(refs.booking_ids, ["B-140", "B-104"])

    def test_over_budget_context_is_typed(self):
        cases = {c["case_id"]: c for c in json.loads((DATA / "context_cases.json").read_text(encoding="utf-8"))}
        over = build_prompt(SCHEMA_GUIDED, cases["ctx-over"]["message"], cases["ctx-over"]["history"])
        self.assertIsInstance(over, ContextLimitExceeded)
        heavy = build_prompt(SCHEMA_GUIDED, cases["ctx-heavy"]["message"], cases["ctx-heavy"]["history"])
        self.assertLessEqual(heavy.input_tokens, 2400)
        self.assertEqual(heavy.messages[-1]["content"], cases["ctx-heavy"]["message"])


if __name__ == "__main__":
    unittest.main()
