"""Your regression cases (tests/regression_cases.json): inputs with the expected record.

Each case: {"case_id", "message", "expected": {intent, booking_id, room_id, topic, missing_fields},
"error_category", "fixes"}. The checks below keep the cases honest: the expected record must be
one that the application rules can produce for that message.
"""

import json
import unittest
from pathlib import Path

from src.config import DATA
from src.references import extract_references
from src.schema import FIELD_ORDER, REQUIRED_FIELDS, IntakeRecord

CASES = json.loads((Path(__file__).with_name("regression_cases.json")).read_text(encoding="utf-8"))


def known_messages() -> set[str]:
    out = set()
    for name in ("dev_messages.jsonl", "heldout_messages.jsonl", "live_messages.jsonl"):
        for line in (DATA / name).read_text(encoding="utf-8").splitlines():
            if line.strip():
                out.add(json.loads(line)["message"])
    return out


class RegressionCases(unittest.TestCase):
    def test_there_are_at_least_two_new_cases(self):
        self.assertGreaterEqual(len(CASES), 2)
        self.assertEqual(len({c["case_id"] for c in CASES}), len(CASES))
        known = known_messages()
        for case in CASES:
            self.assertNotIn(case["message"], known, f"{case['case_id']} copies an existing message")
            self.assertGreaterEqual(len(case["fixes"].split()), 5, f"{case['case_id']}: explain what it fixes")
            self.assertTrue(case["error_category"].strip())

    def test_expected_records_follow_the_application_rules(self):
        for case in CASES:
            with self.subTest(case=case["case_id"]):
                rec = IntakeRecord.model_validate(case["expected"]).model_dump()
                refs = extract_references(case["message"])
                required = REQUIRED_FIELDS[rec["intent"]]
                for name, found in (("booking_id", refs.booking_ids), ("room_id", refs.room_ids)):
                    if rec[name] is not None:
                        self.assertIn(name, required)
                        self.assertEqual(found, [rec[name]])
                missing = [f for f in FIELD_ORDER if f in required and rec[f] is None]
                self.assertEqual(rec["missing_fields"], missing)


if __name__ == "__main__":
    unittest.main()
