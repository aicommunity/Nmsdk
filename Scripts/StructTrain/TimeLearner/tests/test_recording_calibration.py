"""Compact matrix representation tests; no native execution is inferred."""
import copy
from contextlib import ExitStack
from pathlib import Path
import tempfile
import unittest
from . import test_recording_proofs as proof_fixtures
from ..recording_proofs import ProofContext
from ..recording_calibration import decode_calibration_matrix
from ..model_identity import canonical_model_sha256 as sha
from ..recognition_trial_evidence import _TrialModel, _audit_recognition_observation


class RecordingCalibrationTest(unittest.TestCase):
    def fixture(self, root, stack):
        legacy, packets, requests, declarations = [], [], [], []
        for trial in ('first', 'second'):
            directory = root/trial
            directory.mkdir()
            row, packet, record, index, duration = proof_fixtures.RecordingProofSourceTest().fixture(directory, trial_id=trial)
            record = {**record, 'path': trial+'/'+record['path']}
            declarations.append(dict(container=record, index=index, maximum_index_bytes=1048576,
                                     content_ids=[packet['samples_ref']['content_id']]))
            legacy.append(row)
            packets.append(packet)
            requests.append({**{k: row[k] for k in ('run_id', 'trial_id', 'sample_id', 'label', 'pattern_hash',
                'pattern_isi', 'maximum_samples', 'reset_policy')}, 'duration': duration, 'record_threshold_potential': False})
        matrix = dict(kind='native_calibration_matrix', schema_version=2, requests=requests, observations=packets)
        return legacy, matrix, stack.enter_context(ProofContext(root, declarations))

    def test_compact_rows_retain_legacy_semantic_hash_and_waveform_audit(self):
        with tempfile.TemporaryDirectory() as name, ExitStack() as stack:
            legacy, matrix, source = self.fixture(Path(name), stack)
            before = copy.deepcopy(matrix)
            decoded = decode_calibration_matrix(matrix, proof_source=source)
            self.assertEqual(matrix, before)
            self.assertEqual(sha(decoded), sha(dict(requests=matrix['requests'], observations=legacy)))
            model = _TrialModel('a'*64, 2, False, 2000., 'LTZone', ())
            for view, original in zip(decoded['observations'], legacy):
                self.assertEqual(_audit_recognition_observation(view, model), _audit_recognition_observation(original, model))
                self.assertLessEqual(len(view['samples'].cache), 2)

    def test_missing_context_and_unknown_representation_refuse(self):
        with tempfile.TemporaryDirectory() as name, ExitStack() as stack:
            _, matrix, source = self.fixture(Path(name), stack)
            with self.assertRaisesRegex(ValueError, 'proof_source_required'):
                decode_calibration_matrix(matrix)
            for schema in (True, 1, 3):
                bad = {**matrix, 'schema_version': schema}
                with self.assertRaises(ValueError):
                    decode_calibration_matrix(bad, proof_source=source)

    def test_duplicate_observation_or_changed_request_duration_refuses(self):
        with tempfile.TemporaryDirectory() as name, ExitStack() as stack:
            _, matrix, source = self.fixture(Path(name), stack)
            duplicate = copy.deepcopy(matrix)
            duplicate['observations'][1] = duplicate['observations'][0]
            with self.assertRaisesRegex(ValueError, 'unexpected_calibration_proof_observation'):
                decode_calibration_matrix(duplicate, proof_source=source)
            changed = copy.deepcopy(matrix)
            changed['requests'][0]['duration'] *= 2
            with self.assertRaisesRegex(ValueError, 'semantics_changed'):
                decode_calibration_matrix(changed, proof_source=source)

    def test_source_routes_require_declared_existing_content(self):
        with tempfile.TemporaryDirectory() as name, ExitStack() as stack:
            _, matrix, context = self.fixture(Path(name), stack)
            changed = copy.deepcopy(matrix['observations'][0])
            changed['samples_ref']['content_id'] = 'b'*64
            with self.assertRaisesRegex(ValueError, 'source_missing'):
                context.resolve(changed, .001)
            context.close()
            with self.assertRaisesRegex(ValueError, 'context_closed'):
                context.resolve(matrix['observations'][0], .001)

    def test_missing_and_duplicate_source_declarations_refuse(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            _, packet, record, index, _ = proof_fixtures.RecordingProofSourceTest().fixture(root)
            declaration = dict(container=record, index=index, maximum_index_bytes=1048576,
                               content_ids=[packet['samples_ref']['content_id']])
            with self.assertRaises(ValueError):
                ProofContext(root, [declaration, declaration])
            declaration['content_ids'] = ['b'*64]
            with self.assertRaisesRegex(ValueError, 'object_missing'):
                ProofContext(root, [declaration])

    def test_empty_and_partial_matrices_keep_explicit_representation(self):
        from ..recording_calibration import check_matrix_representation
        legacy = dict(requests=[], observations=[])
        compact = dict(kind='native_calibration_matrix', schema_version=2, **legacy)
        self.assertIs(check_matrix_representation(legacy, compact=False), legacy)
        self.assertIs(check_matrix_representation(compact, compact=True), compact)
        partial = {**compact, 'requests': [{}]}
        self.assertIs(check_matrix_representation(partial, compact=True), partial)
        for value, binary in ((legacy, True), (compact, False),
                              ({**compact, 'schema_version': True}, True),
                              ({**compact, 'observations': [{}]}, True)):
            with self.assertRaises(ValueError):
                check_matrix_representation(value, compact=binary)
