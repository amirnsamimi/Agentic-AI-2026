"""Sample tests: one happy-path check per step. Run: python -m unittest -v test.sample_test"""

import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.client import DirectClient  # noqa: E402
from src.intake import build_prompt, parse_model_output, validate_intake  # noqa: E402
from src.metrics import score_row, summarize  # noqa: E402
from src.provider import ReplayTransport  # noqa: E402
from src.recommend import recommend_model  # noqa: E402
from src.references import extract_references  # noqa: E402
from src.schema import IntakeAccepted  # noqa: E402

SYSTEM = (ROOT / "prompts" / "schema_guided.txt").read_text(encoding="utf-8").strip()


class SampleTests(unittest.TestCase):
    def test_step1_client_replays_a_recorded_answer(self):
        transport = ReplayTransport.from_files(ROOT / "data" / "recordings" / "schema_guided.jsonl")
        messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "وضعیت رزرو B-206 چیه؟"}]
        call = DirectClient(transport).complete(messages, case_id="dev-04", prompt_version="schema_guided")
        self.assertEqual(transport.requests[0]["payload"]["max_completion_tokens"], 512)
        self.assertIn("B-206", call.text)
        self.assertGreater(call.input_tokens, 0)

    def test_step2_record_keeps_only_verified_ids(self):
        message = "میشه برای رزرو B-۱۰۴ مهمون بیارم؟"
        self.assertEqual(extract_references(message).booking_ids, ["B-104"])
        raw = '{"intent": "booking_policy", "booking_id": "B-۱۰۴", "room_id": null, "topic": "guest_access"}'
        record = validate_intake(parse_model_output(raw), message)
        self.assertEqual((record.booking_id, record.missing_fields), ("B-104", []))

    def test_step3_bad_output_and_long_context_are_typed(self):
        self.assertEqual(parse_model_output("not json").reason, "invalid_json")
        cases = json.loads((ROOT / "data" / "context_cases.json").read_text(encoding="utf-8"))
        self.assertEqual(build_prompt(SYSTEM, cases[1]["message"]).kind, "context_limit")

    def test_step4_metrics_count_a_correct_row(self):
        raw = '{"intent": "other", "booking_id": null, "room_id": null, "topic": null}'
        outcome = IntakeAccepted(record=validate_intake(parse_model_output(raw), "ممنون"))
        expected = {"intent": "other", "booking_id": None, "room_id": None, "topic": None, "missing_fields": []}
        summary = summarize([score_row("x", outcome, expected)])
        self.assertEqual((summary["schema_validity"], summary["intent_accuracy"]), (1.0, 1.0))

    def test_step5_recommendation_uses_the_frozen_profiles(self):
        data = json.loads((ROOT / "data" / "model_profiles.json").read_text(encoding="utf-8"))
        self.assertEqual(recommend_model(data["profiles"], data["constraints"])["profile_id"], "nano")

    def test_step6_results_file_has_replay_rows(self):
        with (ROOT / "evidence" / "results.csv").open(encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertGreaterEqual(sum(r["mode"] == "replay" for r in rows), 96)


if __name__ == "__main__":
    unittest.main()
