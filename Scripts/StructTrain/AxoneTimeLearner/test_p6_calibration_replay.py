"""Mutations of the actual read-only replay checks; execute only on .15."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('p6_calibration_replay', Path(__file__).with_name('Compare-Server15P6CalibrationReplay.py'))
reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader)


class ReplayChecks(unittest.TestCase):
    def test_archive_role_preserves_positive_and_negative_reader_outcomes(self):
        spec = importlib.util.spec_from_file_location('replay_archive_adapter', Path(__file__).with_name('Seal-Server15Attempt.py'))
        adapter = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(adapter)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for complete in (False, True):
                (root / 'result.json').write_text(json.dumps(dict(kind='axone_p6_calibration_replay_analysis',
                    analysis_complete=complete)), encoding='utf-8')
                status = adapter.terminal(root, 'analysis')
                self.assertIs(status['analysis_complete'], complete)
                self.assertIsNone(status['scientific_verdict'])

    def test_equal_csv_retains_the_exact_byte_digest(self):
        raw = b'tick,source\n0,0\n1,1\n'
        value = reader.compare_trace('span25_case', 'cal0', raw, bytes(raw))
        self.assertEqual(value, dict(id='cal0', bytes=len(raw), sha256=reader.sha(raw)))

    def test_changed_csv_and_newline_conversion_are_rejected(self):
        raw = b'tick,source\n0,0\n1,1\n'
        for changed in (raw.replace(b'1,1', b'1,0'), raw.replace(b'\n', b'\r\n')):
            with self.subTest(changed=changed), self.assertRaisesRegex(RuntimeError, 'replay_csv_bytes_changed'):
                reader.compare_trace('span25_case', 'cal0', raw, changed)

    def test_missing_duplicate_or_replaced_window_is_rejected(self):
        rows = [dict(id=f'cal{i}') for i in range(17)]
        reader.complete_windows(rows)
        for changed in (rows[:-1], [*rows[:-1], rows[0]], [*rows[:-1], dict(id='test0')]):
            with self.subTest(changed=changed), self.assertRaisesRegex(RuntimeError, 'seventeen_characterization'):
                reader.complete_windows(changed)

    def test_changed_parent_corpus_and_imported_model_are_rejected(self):
        old = dict(case_id='span25_case', parent_native_manifest_sha256='a'*64,
                   parent_analysis_manifest_sha256='b'*64, corpus_sha256=reader.sha(b'corpus'),
                   imported_identity=dict(tree_sha256='c'*64))
        study = dict(id='span25_case', span_ms=25, complete=True, classification_evaluated=True,
                     parent_native_manifest_sha256='a'*64, parent_analysis_manifest_sha256='b'*64)
        reader.same_parent(old, study, b'corpus', old['imported_identity'])
        for key in ('parent_native_manifest_sha256', 'parent_analysis_manifest_sha256', 'id', 'span_ms', 'complete'):
            changed = copy.deepcopy(study)
            changed[key] = None
            with self.subTest(key=key), self.assertRaisesRegex(RuntimeError, 'p5_parent_changed'):
                reader.same_parent(old, changed, b'corpus', old['imported_identity'])
        for corpus, identity in ((b'changed', old['imported_identity']), (b'corpus', {})):
            with self.assertRaisesRegex(RuntimeError, 'p5_parent_changed'):
                reader.same_parent(old, study, corpus, identity)


if __name__ == '__main__':
    unittest.main()
