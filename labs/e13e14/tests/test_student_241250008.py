"""Negative artifact boundaries for the E13 gate; no partner/teacher test claims."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from handoff_a_to_b import checked_artifact, make_handoff
import test_handoff as base_fixture
from test_handoff import artifact


class PersonalHandoffBoundaries(unittest.TestCase):
    def setUp(self):
        fixture = base_fixture.HandoffTests(methodName='test_live_a_report_becomes_b_input_with_provenance')
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.fixture = fixture

    def change_stage(self, change):
        f = self.fixture
        path = f.root / 'incremental-check.json'
        stage = json.loads(path.read_text())
        change(stage)
        path.write_text(json.dumps(stage) + '\n')
        result = json.loads(f.result_path.read_text())
        result['stages'][0]['artifact'] = artifact(path, f.root, f.job)
        f.result_path.write_text(json.dumps(result))

    def test_report_trace_from_another_task_is_refused_after_rehash(self):
        self.change_stage(lambda s: s.update(trace_id='trace-other'))
        with self.assertRaisesRegex(ValueError, 'identity or target mismatch'):
            make_handoff(self.fixture.result_path, self.fixture.sha)

    def test_data_commit_from_another_revision_is_refused_after_rehash(self):
        self.change_stage(lambda s: s['data'].update(commit='b' * 40))
        with self.assertRaisesRegex(ValueError, 'identity or target mismatch'):
            make_handoff(self.fixture.result_path, self.fixture.sha)

    def test_nested_artifact_from_another_job_is_refused(self):
        self.change_stage(lambda s: s['artifacts'][0].update(uri='artifact://job-other/incremental-report.json'))
        with self.assertRaisesRegex(ValueError, 'another job'):
            make_handoff(self.fixture.result_path, self.fixture.sha)

    def test_correct_hash_with_wrong_byte_count_is_refused(self):
        self.change_stage(lambda s: s['artifacts'][0].update(bytes=999))
        with self.assertRaisesRegex(ValueError, 'hash or size mismatch'):
            make_handoff(self.fixture.result_path, self.fixture.sha)

    def test_relative_traversal_is_refused_even_with_correct_hash(self):
        with tempfile.TemporaryDirectory() as d:
            parent = Path(d)
            run = parent / 'run'
            run.mkdir()
            outside = parent / 'outside.json'
            outside.write_text('{}\n')
            item = artifact(outside, parent, 'job-example')
            item['uri'] = 'artifact://job-example/../outside.json'
            with self.assertRaisesRegex(ValueError, 'outside the run'):
                checked_artifact(run, item, 'job-example')


class PersonalScannerBoundary(unittest.TestCase):
    def test_nonexistent_log_is_incomplete_not_clean(self):
        scanner = Path(__file__).resolve().parents[1] / 'scan_runtime_logs.py'
        with tempfile.TemporaryDirectory() as d:
            result = subprocess.run([sys.executable, str(scanner), str(Path(d) / 'missing.log')],
                                    text=True, capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn('SCAN_ERROR', result.stderr)


if __name__ == '__main__':
    unittest.main()
