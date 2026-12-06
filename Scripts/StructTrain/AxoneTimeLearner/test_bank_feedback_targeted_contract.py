"""Fault checks for the new native selection and immutable engineering inputs."""
import ast
import copy
import importlib.util
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
import bank_feedback_targeted_contract as contract


class TargetedBankContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path(os.environ['AXONE_BANK_SOURCE'])
        cls.tools = Path(os.environ['AXONE_BANK_TOOLS'])
        cls.work = Path(os.environ['AXONE_BANK_WORK'])
        cls.declaration = dict(root_commit=os.environ['AXONE_BANK_TOOLS_COMMIT'],
            records=[contract.source_record(cls.tools, Path(name).name) | {'workspace_path': name} for name in contract.TOOLS])
        cls.value = contract.contract(cls.source, cls.declaration)
        spec = importlib.util.spec_from_file_location('bank_targeted_gate_tests', cls.tools / 'Run-Server15NativeGate.py')
        cls.gate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.gate)

    def fixture(self):
        root = Path(tempfile.mkdtemp(prefix='bank-contract-fixture-', dir=self.work)).resolve()
        self.assertEqual(root.parent, self.work.resolve())
        names = list(contract.SOURCES) + [contract.INDEX_NAME]
        index = contract.read(self.source / contract.INDEX_NAME)
        names += [(Path(contract.INDEX_NAME).parent / row['file']).as_posix() for row in index['conditions']]
        for name in names:
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.source / name, target)
        return root

    def test_exact_thirteen_real_case_selection(self):
        ids = self.gate.declared_tests(self.value, '', 'all')
        self.assertEqual(len(ids), 13)
        self.assertEqual(ids[-1], contract.COHORT_ID)
        self.assertEqual(len(set(ids)), 13)

    def test_wrong_budget_is_rejected_before_artifact_or_model_access(self):
        with self.assertRaisesRegex(ValueError, 'limits_changed'):
            contract.admit_runtime(self.value, self.source, self.tools / 'Run-Server15NativeGate.py',
                data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data'), runtime=Path('not-used'), cache=Path('not-used'),
                wall_seconds=1, memory_bytes=8 * 1024**3, partition='all', case_id=None)

    def test_duplicate_native_case_is_rejected(self):
        value = copy.deepcopy(self.value)
        value['expected_test_ids'][-1] = value['expected_test_ids'][0]
        with self.assertRaises(ValueError):
            contract.validate(value, self.source)

    def test_missing_cohort_case_is_rejected(self):
        value = copy.deepcopy(self.value)
        value['expected_test_ids'].pop()
        with self.assertRaises(ValueError):
            contract.validate(value, self.source)

    def test_reordered_cases_are_rejected(self):
        value = copy.deepcopy(self.value)
        value['expected_test_ids'][0:2] = value['expected_test_ids'][1::-1]
        with self.assertRaises(ValueError):
            contract.validate(value, self.source)

    def test_partial_partition_cannot_select_a_different_gate(self):
        with self.assertRaises(RuntimeError):
            self.gate.declared_tests(self.value, '', 'linear')

    def test_missing_metadata_verifier_is_rejected(self):
        tools = copy.deepcopy(self.declaration)
        tools['records'].pop()
        with self.assertRaisesRegex(ValueError, 'tools_inventory'):
            contract.contract(self.source, tools)

    def test_malformed_tool_hash_is_rejected(self):
        tools = copy.deepcopy(self.declaration)
        tools['records'][0]['canonical_lf_sha256'] = 'bad'
        with self.assertRaisesRegex(ValueError, 'tools_record'):
            contract.contract(self.source, tools)

    def test_replaced_signal_source_in_condition_is_rejected(self):
        root = self.fixture()
        index = contract.read(root / contract.INDEX_NAME)
        path = root / Path(contract.INDEX_NAME).parent / index['conditions'][0]['file']
        value = contract.read(path)
        value['source']['class'] = 'NSPNeuronGen'
        path.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError, 'condition_bytes_changed'):
            contract.contract(root, self.declaration)

    def test_old_duplicate_new_only_names_are_rejected(self):
        root = self.fixture()
        path = root / 'Tests/Integration/Support/AxoneArborTrainingCohortChecks.inc'
        path.write_text(path.read_text().replace('duplicate-controller.json', 'duplicate-receiver.json'))
        with self.assertRaisesRegex(ValueError, 'new_only_names_not_fixed'):
            contract.contract(root, self.declaration)

    def test_threshold_change_after_declaration_is_rejected(self):
        root = self.fixture()
        path = root / 'Tests/Integration/Support/AxoneBankFeedbackControl.h'
        path.write_text(path.read_text().replace('zone->Threshold=.0035;', 'zone->Threshold=.006;'))
        with self.assertRaisesRegex(ValueError, 'actual_control_constants'):
            contract.contract(root, self.declaration)

    def test_all_old_gate_counts_are_preserved(self):
        parsed = ast.parse((self.source / 'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py').read_bytes())
        assignment = next(node for node in parsed.body if isinstance(node, ast.Assign) and
                          any(isinstance(target, ast.Name) and target.id == 'OBSERVATION_COUNTS' for target in node.targets))
        prior = ast.literal_eval(assignment.value)
        self.assertNotIn(contract.KIND, prior)
        self.assertEqual(self.gate.OBSERVATION_COUNTS, prior | {contract.KIND: 13})


if __name__ == '__main__':
    unittest.main()
