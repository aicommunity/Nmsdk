"""Fail closed on old runtime selection, missing guards and unclosed builds."""
import ast
import copy
import importlib.util
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock
import packet_readiness_runtime_contract as contract


class PacketReadinessRuntimeContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path(os.environ['AXONE_READINESS_SOURCE'])
        cls.tools = Path(os.environ['AXONE_READINESS_TOOLS'])
        cls.work = Path(os.environ['AXONE_READINESS_WORK'])
        cls.metadata = dict(root_commit=os.environ['AXONE_READINESS_TOOLS_COMMIT'],
            records=[contract.source_record(cls.tools, Path(name).name) | {'workspace_path': name} for name in contract.TOOLS])
        cls.value = contract.contract(cls.source, cls.metadata)
        spec = importlib.util.spec_from_file_location('readiness21_gate_checks', cls.tools/'Run-Server15NativeGate.py')
        cls.gate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.gate)

    def fixture(self):
        root = Path(tempfile.mkdtemp(prefix='readiness21-', dir=self.work)).resolve()
        self.assertEqual(root.parent, self.work.resolve())
        for name in contract.SOURCES:
            target = root/name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.source/name, target)
        return root

    def test_exact21_keep_old17_and_all_four_native_guards(self):
        ids = self.gate.declared_tests(self.value, '', 'all')
        policy = contract.read(self.source/contract.SOURCE_NAME)
        self.assertEqual(set(ids), set(policy['retained_startup_test_ids']) |
            {contract.SUITE + name for name in policy['new_fixture_names']})
        self.assertEqual(len(ids), 21)

    def test_old17_cannot_replace_the_new_gate(self):
        value = copy.deepcopy(self.value)
        value['expected_test_ids'] = value['expected_test_ids'][:17]
        with self.assertRaises(RuntimeError):
            self.gate.declared_tests(value, '', 'all')

    def test_partial_partition_cannot_select_another_inventory(self):
        with self.assertRaises(RuntimeError):
            self.gate.declared_tests(self.value, '', 'linear')

    def test_case_selector_is_rejected_before_artifact_access(self):
        with self.assertRaisesRegex(ValueError, 'limits_changed'):
            contract.admit_runtime(self.value, self.source, self.tools/'Run-Server15NativeGate.py',
                data=self.work, runtime=self.work, cache=self.work, wall_seconds=86400,
                memory_bytes=8*1024**3, partition='all', case_id=self.value['expected_test_ids'][0])

    def test_changed_budget_is_rejected_before_artifact_access(self):
        with self.assertRaisesRegex(ValueError, 'limits_changed'):
            contract.admit_runtime(self.value, self.source, self.tools/'Run-Server15NativeGate.py',
                data=self.work, runtime=self.work, cache=self.work, wall_seconds=43200,
                memory_bytes=8*1024**3, partition='all', case_id=None)

    def test_metadata_helper_cannot_be_omitted(self):
        tools = copy.deepcopy(self.metadata)
        tools['records'].pop()
        with self.assertRaisesRegex(ValueError, 'tools_inventory'):
            contract.contract(self.source, tools)

    def test_invalid_metadata_digest_is_rejected(self):
        tools = copy.deepcopy(self.metadata)
        tools['records'][0]['canonical_lf_sha256'] = 'bad'
        with self.assertRaisesRegex(ValueError, 'tools_record'):
            contract.contract(self.source, tools)

    def test_foreign_readiness_policy_cannot_be_changed(self):
        root = self.fixture()
        path = root/contract.SOURCE_NAME
        value = contract.read(path)
        value['foreign_readiness_not_repaired'] = False
        path.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError, 'source_configuration_changed'):
            contract.contract(root, self.metadata)

    def test_equivalent_text_EOLs_preserve_the_canonical_recipe(self):
        root = self.fixture()
        for name in contract.SOURCES:
            path = root/name
            path.write_bytes(path.read_bytes().replace(b'\r\n', b'\n'))
        self.assertEqual(contract.contract(root, self.metadata), self.value)
        for name in contract.SOURCES:
            path = root/name
            path.write_bytes(path.read_bytes().replace(b'\n', b'\r\n'))
        self.assertEqual(contract.contract(root, self.metadata), self.value)

    def test_native_source_build_cannot_disappear(self):
        root = self.fixture()
        path = root/'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborInterleavedTraining.cpp'
        path.write_text(path.read_text().replace('data->Build();', ''))
        with self.assertRaisesRegex(ValueError, 'owned_readiness_or_diagnostics_missing'):
            contract.contract(root, self.metadata)

    def test_readiness_guard_fixture_cannot_be_omitted(self):
        root = self.fixture()
        path = root/'Tests/Integration/Support/AxoneArborInterleavedTrainingChecks.inc'
        path.write_text(path.read_text().replace('ForeignUnreadyPacketIsRejectedWithoutNativeRebuild', 'AnotherFixture'))
        with self.assertRaisesRegex(ValueError, 'actual_test_missing'):
            contract.contract(root, self.metadata)

    def test_safe_steps_cannot_be_promoted_to_full_scientific_P8(self):
        value = copy.deepcopy(self.value)
        value['strict_window_round_robin_verified'] = True
        value['full_P8_completed'] = True
        with self.assertRaisesRegex(ValueError, 'recipe_changed'):
            contract.validate(value, self.source)

    def test_d23_cannot_be_selected_as_the_compiled_source(self):
        with mock.patch.object(contract, 'git', return_value=b'd23db61ea8a51d341b88c1be1fb756560437b141\n'):
            with self.assertRaisesRegex(ValueError, 'compiled_source'):
                contract.admit_source(self.value, self.source, self.tools/'Run-Server15NativeGate.py')

    def test_new_kind_requires_the_artifact_helper_before_native(self):
        tree = ast.parse((self.tools/'Run-Server15NativeGate.py').read_bytes())
        binding = next(node for node in ast.walk(tree) if isinstance(node, ast.Assign) and
            any(isinstance(target, ast.Name) and target.id == 'cohort_helper' for target in node.targets))
        self.assertIsInstance(binding.value, ast.Subscript)
        self.assertEqual(ast.literal_eval(binding.value.value)[contract.KIND], 'packet_readiness_runtime_contract.py')
        guard = next(node for node in ast.walk(tree) if isinstance(node, ast.If) and
            any(child is binding for child in ast.walk(node)) and isinstance(node.test, ast.Compare) and
            any(isinstance(op, ast.In) for op in node.test.ops))
        self.assertIn(contract.KIND, ast.literal_eval(guard.test.comparators[0]))

    def build_read_values(self):
        job = dict(execution='completed', validity='valid', returncode=0,
            all_processes_closed=True, descendants_terminated=False,
            process_times=dict(creation_filetime='134411203940100265'))
        owner = dict(finished=True, complete=True, build_owned_job=copy.deepcopy(job))
        controller = dict(finished=True, complete=True, full_sdk_compiled=True,
            compiled_root=contract.ROOT, required_linked_inventory=344,
            targeted_native_count=21, all_seven_reference_sources_unchanged=True)
        identity = dict(pid=5904, creation_filetime='134411203940100265')
        request = dict(memory_bytes=8*1024**3, maximum_processes=64,
            maximum_wall_seconds=21600, arguments=['--build'])
        return [owner, controller, job, identity, request]

    def test_build_owner_waiting_for_auxiliaries_cannot_admit_runtime(self):
        values = self.build_read_values()
        values[0]['complete'] = False
        with mock.patch.object(contract, 'read', side_effect=values):
            with self.assertRaisesRegex(ValueError, 'build_not_finished'):
                contract.completed_build(self.source, data=self.work, cache=self.work)

    def test_forced_build_job_cannot_be_promoted_by_a_completed_controller(self):
        values = self.build_read_values()
        values[2]['descendants_terminated'] = True
        values[0]['build_owned_job'] = copy.deepcopy(values[2])
        with mock.patch.object(contract, 'read', side_effect=values):
            with self.assertRaisesRegex(ValueError, 'build_job_not_naturally_closed'):
                contract.completed_build(self.source, data=self.work, cache=self.work)

    def test_reused_build_pid_with_another_creation_time_is_rejected(self):
        values = self.build_read_values()
        values[3]['creation_filetime'] = '134411203940100266'
        with mock.patch.object(contract, 'read', side_effect=values):
            with self.assertRaisesRegex(ValueError, 'build_identity'):
                contract.completed_build(self.source, data=self.work, cache=self.work)

    def test_all_old_gate_counts_are_retained(self):
        def counts(path):
            tree = ast.parse(path.read_bytes())
            node = next(node for node in tree.body if isinstance(node, ast.Assign) and
                any(isinstance(target, ast.Name) and target.id == 'OBSERVATION_COUNTS' for target in node.targets))
            return ast.literal_eval(node.value)
        before = counts(self.source/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py')
        current = counts(self.tools/'Run-Server15NativeGate.py')
        self.assertTrue(before.items() <= current.items())
        self.assertEqual(current[contract.KIND], 21)


if __name__ == '__main__':
    unittest.main()
