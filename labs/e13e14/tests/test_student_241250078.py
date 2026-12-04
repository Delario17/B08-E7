"""Student 241250078 boundaries for E13 handoff and E14 orchestration."""

import json
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from handoff_a_to_b import make_handoff
import orchestrate
import test_handoff


class Student241250078HandoffTests(unittest.TestCase):
    def setUp(self):
        fixture = test_handoff.HandoffTests(
            methodName="test_live_a_report_becomes_b_input_with_provenance"
        )
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.fixture = fixture

    def rewrite_result(self, change):
        result = json.loads(self.fixture.result_path.read_text())
        change(result)
        self.fixture.result_path.write_text(json.dumps(result) + "\n")

    def test_duplicate_incremental_stage_is_rejected(self):
        self.rewrite_result(lambda result: result["stages"].append(
            dict(result["stages"][0])
        ))
        with self.assertRaisesRegex(ValueError, "Expected one incremental-check"):
            make_handoff(self.fixture.result_path, self.fixture.sha)

    def test_valid_bytes_at_unexpected_stage_path_are_rejected(self):
        alternate = self.fixture.root / "renamed-stage.json"
        alternate.write_bytes((self.fixture.root / "incremental-check.json").read_bytes())

        def change(result):
            result["stages"][0]["artifact"] = test_handoff.artifact(
                alternate, self.fixture.root, self.fixture.job
            )

        self.rewrite_result(change)
        with self.assertRaisesRegex(ValueError, "Unexpected stage artifact path"):
            make_handoff(self.fixture.result_path, self.fixture.sha)

    def test_uppercase_sha_is_not_treated_as_canonical_commit(self):
        with self.assertRaisesRegex(ValueError, "complete lowercase Git SHA"):
            make_handoff(self.fixture.result_path, self.fixture.sha.upper())


class Student241250078OrchestrationTests(unittest.TestCase):
    def test_course_path_cannot_escape_repository(self):
        with self.assertRaisesRegex(ValueError, "Path escapes repository"):
            orchestrate.host_path("/course/../outside")

    def test_compose_output_must_be_under_work(self):
        with tempfile.TemporaryDirectory(dir=orchestrate.ROOT) as directory:
            out = Path(directory) / "evidence"
            with self.assertRaisesRegex(ValueError, "Output must be inside work"):
                orchestrate.execute({}, out)


if __name__ == "__main__":
    unittest.main()
