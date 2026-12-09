"""The 12-case malformed-output regression suite (tests/malformed_outputs.json)."""

import json
import unittest
from pathlib import Path

from src.intake import parse_model_output, validate_intake

CASES = json.loads((Path(__file__).with_name("malformed_outputs.json")).read_text(encoding="utf-8"))


class MalformedOutputSuite(unittest.TestCase):
    def test_every_case_matches_its_expected_outcome(self):
        for case in CASES:
            with self.subTest(case=case["case_id"]):
                parsed = parse_model_output(case["raw_output"])
                expected = case["expected"]
                if expected["kind"] == "rejected":
                    self.assertEqual(getattr(parsed, "kind", None), "rejected")
                    self.assertEqual(parsed.reason, expected["reason"])
                else:
                    self.assertEqual(validate_intake(parsed, case["message"]).model_dump(), expected["record"])


if __name__ == "__main__":
    unittest.main()
