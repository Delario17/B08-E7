import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch as mock_patch

import pipeline
from lab import fixture, scan


class Student241250011E13Tests(unittest.TestCase):
    def test_changed_fixed_report_is_rejected_before_repair(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project = root / "project"
            fixture(project)
            report = scan(project)
            target = report["commit"]

            fixed = root / "fixed.json"
            fixed.write_text(json.dumps({
                "schema_version": "e11e12-1",
                "kind": "fixed-md",
                "status": "SUCCEEDED",
                "commit": target,
                "data": report,
            }))
            original_hash = hashlib.sha256(
                fixed.read_bytes()
            ).hexdigest()
            fixed.write_bytes(fixed.read_bytes() + b"\n")

            def fake_build(source, candidate, output,
                           expected_output, timeout):
                output.mkdir(parents=True)
                value = {"status": "SUCCEEDED"}
                (output / "result.json").write_text(json.dumps(value))
                return value

            request = {
                "mode": "e11-b",
                "repo": str(project),
                "base": target,
                "target": target,
                "candidate": str(root / "candidate"),
                "fixed_report": str(fixed),
                "fixed_report_sha256": original_hash,
                "expected_output": "1",
            }

            with mock_patch(
                "draft.autobuild.auto_build", side_effect=fake_build
            ), mock_patch.object(pipeline, "patch") as repair:
                result = pipeline.execute(request, root / "output")

            self.assertEqual(result["status"], "FAILED")
            self.assertEqual(
                result["error"]["code"], "ARTIFACT_HASH_MISMATCH"
            )
            repair.assert_not_called()
            self.assertFalse((root / "output/candidate.patch").exists())


if __name__ == "__main__":
    unittest.main()
