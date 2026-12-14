"""Reject partial selections, source substitutions and premature runtime claims."""
import ast
import copy
import importlib.util
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
import startup_targeted_contract as contract


class StartupTargetedContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path(os.environ['AXONE_STARTUP_SOURCE'])
        cls.tools = Path(os.environ['AXONE_STARTUP_TOOLS'])
        cls.work = Path(os.environ['AXONE_STARTUP_WORK'])
        cls.metadata = dict(root_commit=os.environ['AXONE_STARTUP_TOOLS_COMMIT'],
            records=[contract.source_record(cls.tools, Path(name).name) | {'workspace_path': name} for name in contract.TOOLS])
        cls.value = contract.contract(cls.source, cls.metadata)
        spec = importlib.util.spec_from_file_location('startup_targeted_gate_tests', cls.tools/'Run-Server15NativeGate.py')
        cls.gate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.gate)

    def fixture(self):
        root = Path(tempfile.mkdtemp(prefix='startup-contract-', dir=self.work)).resolve()
        self.assertEqual(root.parent, self.work.resolve())
        for name in contract.SOURCES:
            target = root/name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.source/name, target)
        return root

    def test_exact_seventeen_including_both_sixteen_recipient_algorithms(self):
        ids = self.gate.declared_tests(self.value, '', 'all')
        self.assertEqual(len(ids), 17)
        self.assertEqual(len(set(ids)), 17)
        self.assertIn(contract.SUITE+'SixteenManagedRecipientsKeepTheirOriginalBudgets', ids)
        self.assertIn(contract.SUITE+'SixteenLocalRecipientsRetainAllPhysicalReceivers', ids)

    def test_wrong_budget_is_rejected_before_artifact_access(self):
        with self.assertRaisesRegex(ValueError, 'limits_changed'):
            contract.admit_runtime(self.value, self.source, self.tools/'Run-Server15NativeGate.py',
                data=Path('unused'), runtime=Path('unused'), cache=Path('unused'),
                wall_seconds=1, memory_bytes=8*1024**3, partition='all', case_id=None)

    def test_duplicate_case_is_rejected(self):
        value = copy.deepcopy(self.value)
        value['expected_test_ids'][-1] = value['expected_test_ids'][0]
        with self.assertRaises(ValueError):
            contract.validate(value, self.source)

    def test_missing_sixteen_recipient_case_is_rejected(self):
        value = copy.deepcopy(self.value)
        value['expected_test_ids'].remove(contract.SUITE+'SixteenManagedRecipientsKeepTheirOriginalBudgets')
        with self.assertRaises(ValueError):
            contract.validate(value, self.source)

    def test_reordered_cases_are_rejected(self):
        value = copy.deepcopy(self.value)
        value['expected_test_ids'][0:2] = value['expected_test_ids'][1::-1]
        with self.assertRaises(ValueError):
            contract.validate(value, self.source)

    def test_partial_partition_cannot_select_another_gate(self):
        with self.assertRaises(RuntimeError):
            self.gate.declared_tests(self.value, '', 'linear')

    def test_missing_metadata_verifier_is_rejected(self):
        tools = copy.deepcopy(self.metadata)
        tools['records'].pop()
        with self.assertRaisesRegex(ValueError, 'tools_inventory'):
            contract.contract(self.source, tools)

    def test_malformed_tool_hash_is_rejected(self):
        tools = copy.deepcopy(self.metadata)
        tools['records'][0]['canonical_lf_sha256'] = 'bad'
        with self.assertRaisesRegex(ValueError, 'tools_record'):
            contract.contract(self.source, tools)

    def test_neuron_cannot_replace_the_ordinary_generator(self):
        root = self.fixture()
        path = root/contract.CONFIG_NAME
        value = contract.read(path)
        value['source']['generator_class'] = 'NSPNeuronGen'
        path.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError, 'source_configuration_changed'):
            contract.contract(root, self.metadata)

    def test_old_startup_without_packet_selection_is_rejected(self):
        root = self.fixture()
        path = root/'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborInterleavedTraining.cpp'
        path.write_text(path.read_text().replace('s.SelectPacket(i,true);', ''))
        with self.assertRaisesRegex(ValueError, 'startup_selection_not_fixed'):
            contract.contract(root, self.metadata)

    def test_safe_step_cannot_be_promoted_to_strict_window_or_full_science(self):
        value = copy.deepcopy(self.value)
        value['strict_window_round_robin_verified'] = True
        value['full_P8_completed'] = True
        with self.assertRaises(ValueError):
            contract.validate(value, self.source)

    def test_every_old_gate_count_is_retained(self):
        parsed = ast.parse((self.source/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py').read_bytes())
        assignment = next(node for node in parsed.body if isinstance(node, ast.Assign) and
            any(isinstance(target, ast.Name) and target.id == 'OBSERVATION_COUNTS' for target in node.targets))
        prior = ast.literal_eval(assignment.value)
        self.assertNotIn(contract.KIND, prior)
        self.assertEqual(self.gate.OBSERVATION_COUNTS, prior | {contract.KIND: 17})


if __name__ == '__main__':
    unittest.main()
