"""Faults are synthetic. They never substitute for the pending physical seven."""
import ast
import copy
import importlib.util
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock
import feedback_first_reference_runtime_contract as contract


class FirstReferenceRuntimeContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path(os.environ['AXONE_FEEDBACK_SOURCE'])
        cls.tools = Path(os.environ['AXONE_FEEDBACK_TOOLS'])
        cls.work = Path(os.environ['AXONE_FEEDBACK_WORK'])
        cls.metadata = dict(root_commit=os.environ['AXONE_FEEDBACK_TOOLS_COMMIT'],
            records=[contract.source_record(cls.tools,Path(name).name)|{'workspace_path':name} for name in contract.TOOLS])
        cls.value = contract.contract(cls.source,cls.metadata)
        spec = importlib.util.spec_from_file_location('first_reference7_gate_checks',cls.tools/'Run-Server15NativeGate.py')
        cls.gate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.gate)

    def fixture(self):
        root = Path(tempfile.mkdtemp(prefix='first-reference7-',dir=self.work)).resolve()
        self.assertEqual(root.parent,self.work.resolve())
        for name in contract.SOURCES:
            target = root/name
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(self.source/name,target)
        return root

    def reject_limits(self,**changes):
        args = dict(data=self.work,runtime=self.work,cache=self.work,wall_seconds=contract.WALL,
            memory_bytes=contract.MEMORY,partition='all',case_id=None)
        args.update(changes)
        with self.assertRaisesRegex(ValueError,'limits_changed'):
            contract.admit_runtime(self.value,self.source,self.tools/'Run-Server15NativeGate.py',**args)

    def test_exact_seven_first_references(self):
        selected = self.gate.declared_tests(self.value,'','all')
        self.assertEqual(selected,contract.read(self.source/contract.SOURCE_NAME)['expected_test_ids'])
        self.assertEqual(self.value['gains'],[0,.005,.02,.05,.1,.2,.5])
        self.assertEqual(len(selected),7)

    def test_retained_gain2_cannot_be_inserted_as_an_eighth_native(self):
        value = copy.deepcopy(self.value)
        value['expected_test_ids'].append('RetainedGain2.Baseline')
        with self.assertRaises(RuntimeError):
            self.gate.declared_tests(value,'','all')

    def test_a_partial_partition_is_rejected(self):
        with self.assertRaises(RuntimeError):
            self.gate.declared_tests(self.value,'','linear')

    def test_one_condition_cannot_bypass_whole_series_admission(self):
        self.reject_limits(case_id=self.value['expected_test_ids'][0])

    def test_wall_limit_is_frozen(self):
        self.reject_limits(wall_seconds=contract.WALL*2)

    def test_memory_limit_is_frozen(self):
        self.reject_limits(memory_bytes=contract.MEMORY*2)

    def test_metadata_helper_cannot_be_omitted(self):
        tools = copy.deepcopy(self.metadata)
        tools['records'].pop()
        with self.assertRaisesRegex(ValueError,'tools_inventory'):
            contract.contract(self.source,tools)

    def test_invalid_metadata_digest_is_rejected(self):
        tools = copy.deepcopy(self.metadata)
        tools['records'][0]['canonical_lf_sha256']='bad'
        with self.assertRaisesRegex(ValueError,'tools_record'):
            contract.contract(self.source,tools)

    def test_different_gain_configuration_is_rejected(self):
        root = self.fixture()
        path = root/contract.SOURCE_NAME
        path.write_bytes(path.read_bytes().replace(b'0.0035',b'0.0036'))
        with self.assertRaisesRegex(ValueError,'source_configuration_changed'):
            contract.contract(root,self.metadata)

    def test_text_EOLs_do_not_change_source_recipe(self):
        root = self.fixture()
        for name in contract.SOURCES:
            path = root/name
            path.write_bytes(path.read_bytes().replace(b'\r\n',b'\n'))
        self.assertEqual(contract.contract(root,self.metadata),self.value)
        for name in contract.SOURCES:
            path = root/name
            path.write_bytes(path.read_bytes().replace(b'\n',b'\r\n'))
        self.assertEqual(contract.contract(root,self.metadata),self.value)

    def test_missing_native_gain_condition_is_rejected(self):
        root = self.fixture()
        path = root/'Tests/Integration/Support/AxoneFeedbackFeasibilityChecks.inc'
        path.write_text(path.read_text().replace('Gain0p5FirstReference','AnotherCondition'))
        with self.assertRaisesRegex(ValueError,'actual_test_inventory'):
            contract.contract(root,self.metadata)

    def test_omitted_translation_unit_include_is_rejected(self):
        root = self.fixture()
        path = root/'Tests/Integration/Libraries/Test_PulseLib_AxoneManagedTraining.cpp'
        path.write_text(path.read_text().replace('#include "../Support/AxoneFeedbackFeasibilityChecks.inc"',''))
        with self.assertRaisesRegex(ValueError,'translation_unit_include'):
            contract.contract(root,self.metadata)

    def test_model_units_cannot_be_relabelled_as_calibrated_volts(self):
        value = copy.deepcopy(self.value)
        value['potential_units']='volts'
        value['calibrated_SI_potential_scale']=True
        with self.assertRaisesRegex(ValueError,'recipe_changed'):
            contract.validate(value,self.source)

    def test_first_reference_cannot_be_promoted_to_full_training(self):
        value = copy.deepcopy(self.value)
        value['full_training_executed']=True
        value['full_P8_completed']=True
        with self.assertRaisesRegex(ValueError,'recipe_changed'):
            contract.validate(value,self.source)

    def test_native_negative_verdict_cannot_be_discarded(self):
        value = copy.deepcopy(self.value)
        value['negative_native_wave_verdict_is_retained']=False
        with self.assertRaisesRegex(ValueError,'recipe_changed'):
            contract.validate(value,self.source)

    def test_original_native13_cannot_supply_new_compiled_source(self):
        with mock.patch.object(contract,'git',return_value=b'4429c5d86a709e7a4d0b319f7756944dc9347958\n'):
            with self.assertRaisesRegex(ValueError,'compiled_source'):
                contract.admit_source(self.value,self.source,self.tools/'Run-Server15NativeGate.py')

    def test_new_kind_requires_runtime_helper_in_gate(self):
        tree = ast.parse((self.tools/'Run-Server15NativeGate.py').read_bytes())
        binding = next(node for node in ast.walk(tree) if isinstance(node,ast.Assign) and
            any(isinstance(target,ast.Name) and target.id=='cohort_helper' for target in node.targets))
        self.assertEqual(ast.literal_eval(binding.value.value)[contract.KIND],'feedback_first_reference_runtime_contract.py')
        guard = next(node for node in ast.walk(tree) if isinstance(node,ast.If) and
            any(child is binding for child in ast.walk(node)) and isinstance(node.test,ast.Compare) and
            any(isinstance(op,ast.In) for op in node.test.ops))
        self.assertIn(contract.KIND,ast.literal_eval(guard.test.comparators[0]))

    def build_read_values(self):
        job = dict(execution='completed',validity='valid',returncode=0,
            all_processes_closed=True,descendants_terminated=False,
            process_times=dict(creation_filetime='134411301137252036'))
        owner = dict(finished=True,complete=True,build_owned_job=copy.deepcopy(job))
        controller = dict(finished=True,complete=True,full_sdk_compiled=True,
            compiled_root=contract.ROOT,required_linked_inventory=351,targeted_native_count=7,
            all_eight_reference_sources_unchanged=True)
        identity = dict(pid=13540,creation_filetime='134411301137252036')
        request = dict(memory_bytes=8*1024**3,maximum_processes=64,maximum_wall_seconds=21600,arguments=['--build'])
        return [owner,controller,job,identity,request]

    def test_live_build_cannot_admit_runtime(self):
        values = self.build_read_values()
        values[0]['complete']=False
        with mock.patch.object(contract,'read',side_effect=values):
            with self.assertRaisesRegex(ValueError,'build_not_finished'):
                contract.completed_build(self.source,data=self.work,cache=self.work)

    def test_forced_build_cannot_be_promoted(self):
        values = self.build_read_values()
        values[2]['descendants_terminated']=True
        values[0]['build_owned_job']=copy.deepcopy(values[2])
        with mock.patch.object(contract,'read',side_effect=values):
            with self.assertRaisesRegex(ValueError,'build_job_not_naturally_closed'):
                contract.completed_build(self.source,data=self.work,cache=self.work)

    def test_reused_pid_of_old_syntax_job_is_rejected(self):
        values = self.build_read_values()
        values[3]['creation_filetime']='134411263109649826'
        with mock.patch.object(contract,'read',side_effect=values):
            with self.assertRaisesRegex(ValueError,'build_identity'):
                contract.completed_build(self.source,data=self.work,cache=self.work)

    def test_old_344_linked_build_is_insufficient(self):
        values = self.build_read_values()
        values[1]['required_linked_inventory']=344
        with mock.patch.object(contract,'read',side_effect=values):
            with self.assertRaisesRegex(ValueError,'build_not_finished'):
                contract.completed_build(self.source,data=self.work,cache=self.work)

    def test_changed_build_limits_are_rejected(self):
        values = self.build_read_values()
        values[4]['maximum_wall_seconds']=43200
        with mock.patch.object(contract,'read',side_effect=values):
            with self.assertRaisesRegex(ValueError,'build_limits'):
                contract.completed_build(self.source,data=self.work,cache=self.work)

    def test_all_previous_gate_counts_are_retained(self):
        def counts(path):
            tree = ast.parse(path.read_bytes())
            node = next(node for node in tree.body if isinstance(node,ast.Assign) and
                any(isinstance(target,ast.Name) and target.id=='OBSERVATION_COUNTS' for target in node.targets))
            return ast.literal_eval(node.value)
        before = counts(self.source/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py')
        current = counts(self.tools/'Run-Server15NativeGate.py')
        self.assertTrue(before.items()<=current.items())
        self.assertEqual(current[contract.KIND],7)

    def recovery_documents(self):
        data=Path(os.environ['AXONE_FEEDBACK_BUILD_RECOVERY_DATA'])
        return (contract.read(data/'Reviews/sdk333-closure340-01/verification.json'),
                contract.read(contract.CONTROL/'sdk333-closure340-owner-01/result.json'))

    def test_exact_recovery340_keeps_auxiliary_exits_unknown(self):
        proof,owner=self.recovery_documents()
        contract.validate_recovery340_documents(proof,owner)
        self.assertFalse(proof['actual_closed_build']['scientific_execution_attested'])
        self.assertEqual(self.value['build_metadata_recovery']['auxiliary_exit_times_status'],'unknown')

    def test_recovery_cannot_promote_the_original_owner(self):
        proof,owner=self.recovery_documents();proof['actual_closed_build']['original_owner_complete']=True
        with self.assertRaisesRegex(ValueError,'recovery340_knowledge_changed'):
            contract.validate_recovery340_documents(proof,owner)

    def test_recovery_cannot_invent_individual_auxiliary_exits(self):
        proof,owner=self.recovery_documents();proof['actual_closed_build']['individual_auxiliary_same_handle_exit_attested']=True
        with self.assertRaisesRegex(ValueError,'recovery340_knowledge_changed'):
            contract.validate_recovery340_documents(proof,owner)

    def test_recovery_with_zero_fault_tests_is_rejected(self):
        proof,owner=self.recovery_documents();proof['source_tests']['tests_run']=0
        with self.assertRaisesRegex(ValueError,'recovery340_scope'):
            contract.validate_recovery340_documents(proof,owner)

    def test_unfinished_recovery_owner_is_rejected(self):
        proof,owner=self.recovery_documents();owner['finished']=False
        with self.assertRaisesRegex(ValueError,'recovery340_owner'):
            contract.validate_recovery340_documents(proof,owner)

    def test_forced_recovery_job_cannot_admit_runtime(self):
        proof,owner=self.recovery_documents();owner['owned_job']['descendants_terminated']=True
        with self.assertRaisesRegex(ValueError,'recovery340_owner'):
            contract.validate_recovery340_documents(proof,owner)

    def test_recovery_from_the_old_compiled_source_is_rejected(self):
        proof,owner=self.recovery_documents();proof['compiled_source_closure']['root']['head']='4429c5d86a709e7a4d0b319f7756944dc9347958'
        with self.assertRaisesRegex(ValueError,'recovery340_source'):
            contract.validate_recovery340_documents(proof,owner)

    def test_recovery_cannot_be_promoted_to_scientific_execution(self):
        proof,owner=self.recovery_documents();proof['actual_closed_build']['scientific_execution_attested']=True
        with self.assertRaisesRegex(ValueError,'recovery340_knowledge_changed'):
            contract.validate_recovery340_documents(proof,owner)


if __name__=='__main__':
    unittest.main()
