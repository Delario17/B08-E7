import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pipeline
import server


class Student241250008E12Tests(unittest.TestCase):
    def test_worker_failure_is_persisted_and_idempotent_after_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'jobs'
            request = {'mode': 'e12', 'repo': str(server.ROOT / 'data/student-test'),
                       'base': 'a' * 40, 'target': 'b' * 40}
            store = server.Store(root)
            with patch.object(server, 'execute', side_effect=RuntimeError('controlled worker failure')):
                submitted = store.submit(request, '241250008-worker-failure')
                store.pool.shutdown(wait=True)
            saved = json.loads((root / submitted['job_id'] / 'state.json').read_text())
            self.assertEqual(saved['status'], 'FAILED')
            self.assertEqual(saved['error']['code'], 'WORKER_FAILED')
            self.assertIn('controlled worker failure', saved['error']['message'])
            restarted = server.Store(root)
            try:
                with patch.object(restarted.pool, 'submit') as dispatch:
                    duplicate = restarted.submit(request, '241250008-worker-failure')
                self.assertEqual(duplicate['job_id'], submitted['job_id'])
                self.assertEqual(duplicate['status'], 'FAILED')
                dispatch.assert_not_called()
            finally:
                restarted.pool.shutdown(wait=True)

    def test_valid_json_changed_after_manifest_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            file = root / 'report.json'
            original = {'schema_version': 'e11e12-1', 'status': 'SUCCEEDED'}
            file.write_text(json.dumps(original))
            reference = pipeline.artifact(file, root, 'job-241250008')
            self.assertEqual(pipeline.load_artifact(file, reference['sha256']), original)
            file.write_text(file.read_text() + '\n')
            self.assertEqual(json.loads(file.read_text()), original)
            with self.assertRaises(pipeline.Failure) as failure:
                pipeline.load_artifact(file, reference['sha256'])
            self.assertEqual(failure.exception.code, 'ARTIFACT_HASH_MISMATCH')


if __name__ == '__main__':
    unittest.main()
