"""Real pinned input coverage, packet accounting and source integrity."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from .. import dendr_matrix as matrix


ROOT = Path(__file__).resolve().parents[4]
SNAPSHOT = ROOT/'Bin/Configs/SpikeSamples/StructTrain/DendrTimeLearner2/source-snapshot-v1'


class DendrMatrixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.conditions = matrix.method_conditions(SNAPSHOT)

    def test_complete_real_factor_cells_and_unchanged_initial_states(self):
        cells = Counter((c['method'], c['normalization'], c['receiver_capacity_f'],
                         c['nominal_span_ms']) for c in self.conditions)
        self.assertEqual(len(cells), 40)
        self.assertEqual(set(cells.values()), {16})
        for condition in self.conditions:
            source = json.loads((SNAPSHOT/condition['source_input_record']['snapshot_path']).read_bytes())
            self.assertEqual(condition['initial_state'], source['initial_state'])
            self.assertEqual(condition['source_input_fingerprint_sha256'], source['input_fingerprint_sha256'])
            self.assertFalse(condition['runtime_execution_allowed'])
            self.assertIsNone(condition['measured_coarse_corpus_reference'])
            self.assertIsNone(condition['runtime_binding'])

    def test_physical_budgets_include_references_and_final_reserve(self):
        for condition in self.conditions:
            t = condition['training']; budget = t['physical_packet_limit']
            self.assertEqual(t['unused_physical_remainder'], 2)
            self.assertLessEqual((t['reference_logical_probes']+t['maximum_search_logical_probes'])*6+
                                 t['reserved_final_and_restore_presentations'], budget)
            if condition['variant'] != 'B':
                self.assertEqual(budget, 2048)
                self.assertEqual(t['maximum_search_logical_probes'], 327)
                self.assertEqual(t['reserved_final_and_restore_presentations'], 60)
                self.assertEqual(t['final_verification_repeats'], 2)
            self.assertEqual(t['amplitude_absolute_tolerance'], 1e-5)
            self.assertEqual(t['amplitude_relative_tolerance'],
                             {'B':0., 'F':0., 'F1':.01, 'F5':.05}[condition['variant']])

    def test_branch_overlay_does_not_change_nominal_full_packet(self):
        for condition in self.conditions:
            effective = condition['effective_training_contract']
            self.assertTrue(effective['nominal_and_cal_test_graph_receives_full_packet'])
            self.assertFalse(effective['cal_or_test_used_for_training'])
            self.assertFalse(effective['only_target_presented'])
            if condition['method'] == 'branch':
                self.assertFalse(effective['all_banks_receive_each_training_packet'])
                self.assertEqual(effective['branch_overlay'], 'selected_physical_bank_only_with_exact_restoration')

    def test_tampered_snapshot_bytes_are_rejected(self):
        record = json.loads((SNAPSHOT/'manifest.json').read_bytes())['files'][matrix.INDEX]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root/record['snapshot_path']).write_bytes(b'{}\n')
            with self.assertRaisesRegex(ValueError, 'dendr_source_snapshot_digest'):
                matrix._read_record(root, record)

    def test_unmeasured_manifest_cannot_grant_runtime_execution(self):
        original = matrix.load
        def altered(path):
            result = deepcopy(original(path))
            result['runtime_execution_allowed'] = True
            return result
        with patch.object(matrix, 'load', side_effect=altered):
            with self.assertRaisesRegex(ValueError, 'dendr_source_snapshot_manifest'):
                matrix.method_conditions(SNAPSHOT)

    def test_git_reader_forbids_lazy_fetch_and_maintenance(self):
        with patch.object(matrix.subprocess, 'run') as run:
            run.return_value.returncode = 0
            run.return_value.stdout = b'kept'
            self.assertEqual(matrix._git(SNAPSHOT, 'version'), b'kept')
        args, kwargs = run.call_args
        self.assertEqual(kwargs['env']['GIT_NO_LAZY_FETCH'], '1')
        self.assertEqual(kwargs['env']['GIT_OPTIONAL_LOCKS'], '0')
        self.assertIn('maintenance.auto=false', args[0])


if __name__ == '__main__':
    unittest.main()
