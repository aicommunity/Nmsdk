"""Server-only checks of retained canonical physics and phase continuation.

Uses one real closed Native/auxiliary audit. No sixty-case phase is fabricated
and no Train, Cal, Test or numerical waveform reader is invoked by these tests.
"""
from copy import deepcopy
from pathlib import Path
import socket
import sys
import unittest
from unittest.mock import patch
from types import SimpleNamespace

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
import main_canonical_phase as phase
import run_main_group_batch as batch

h=phase.h


class RetainedCanonical(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        cls.source=Path(r'C:\Projects\nmsdk-axone-sdks\e050760b')
        cls.data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
        cls.seal=h.load('retained_canonical_test_archive',cls.source/h.SCRIPTS/'Seal-Server15Attempt.py')
        cls.native=h.native_case(cls.data,cls.data/'Seals/am-e050760b-014-01/pointer.archive.json',cls.seal,'training')
        cls.runtime=h.read(cls.native['gate']/'runtime.json')
        cls.config=h.read(cls.native['gate']/'main-condition.json')
        cls.result=h.read(cls.data/'Experiments/am-e050760b-014-01-analysis-02/result.json')

    def physics(self,protocol=None,runtime=None):
        return phase.retained_physics(self.source,phase.CANONICAL_ROOT,self.source,
            self.native['protocol'] if protocol is None else protocol,self.runtime if runtime is None else runtime)

    def test_real_compiled_physics_and_complete_library_trees_match(self):
        result=self.physics()
        self.assertEqual(result['cpp_records_compared'],29)
        self.assertGreater(result['root_compilation_files_compared'],result['cpp_records_compared'])
        self.assertEqual(set(result['production_library_trees']),{'Libraries/Nmsdk-PulseLib','Rdk'})
        self.assertFalse(result['scientific_inputs_changed'])

    def test_actual_auxiliary_producer_is_preserved_instead_of_relabelled(self):
        row=phase.retained_row(self.source,phase.CANONICAL_ROOT,self.source,self.native,self.result,self.config,{})
        self.assertEqual(row['compiled_root_commit'],phase.CANONICAL_ROOT)
        self.assertEqual(row['analysis_producer_sha256'],self.result['producer_sha256'])
        self.assertEqual(row['auxiliary_analysis_producer'],self.result['auxiliary_analysis_producer'])
        self.assertEqual(self.result['training']['state'],'InvalidObservation')

    def test_auxiliary_reader_cannot_be_omitted(self):
        result=deepcopy(self.result);del result['auxiliary_analysis_producer']
        with self.assertRaisesRegex(RuntimeError,'auxiliary_reader_required'):
            phase.retained_row(self.source,phase.CANONICAL_ROOT,self.source,self.native,result,self.config,{})

    def test_every_scientific_configuration_field_is_bound(self):
        from Scripts.StructTrain.AxoneTimeLearner.main_recovered_training import SCIENTIFIC_KEYS
        for key in SCIENTIFIC_KEYS:
            with self.subTest(field=key):
                changed=deepcopy(self.config);changed[key]={'unit_only_changed':key}
                with self.assertRaisesRegex(RuntimeError,'scientific_condition_changed'):
                    phase.retained_condition(changed,self.config)

    def test_updated_execution_metadata_does_not_change_scientific_identity(self):
        changed=deepcopy(self.config);changed['execution_limits']={'unit_only_metadata':True}
        self.assertEqual(phase.retained_condition(changed,self.config),phase.retained_condition(self.config,self.config))

    def test_another_compiled_campaign_is_refused(self):
        runtime=deepcopy(self.runtime);runtime['source_closure']['root']['head']='0'*40
        with self.assertRaisesRegex(RuntimeError,'unaccepted_retained_campaign'):self.physics(runtime=runtime)

    def test_legacy_protocol_cannot_be_borrowed(self):
        protocol=deepcopy(self.native['protocol']);protocol['protocol_id']='P4-main-axone-training-v2'
        with self.assertRaisesRegex(RuntimeError,'unaccepted_retained_campaign'):self.physics(protocol=protocol)

    def test_changed_declared_cpp_is_refused(self):
        protocol=deepcopy(self.native['protocol'])
        next(r for r in protocol['source_records'] if r['workspace_path'].endswith('.cpp'))['canonical_lf_sha256']='0'*64
        with self.assertRaisesRegex(RuntimeError,'retained_cpp_changed'):self.physics(protocol=protocol)

    def test_shared_native_implementation_cannot_be_omitted(self):
        protocol=deepcopy(self.native['protocol'])
        protocol['source_records']=[r for r in protocol['source_records'] if
            r['workspace_path']!='Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp']
        with self.assertRaisesRegex(RuntimeError,'native_implementation_missing'):self.physics(protocol=protocol)

    def test_changed_production_library_tree_is_refused(self):
        original=phase.subprocess.check_output
        def changed(command,**kwargs):
            if command[-1]=='HEAD^{tree}':return ('0'*40+'\n').encode()
            return original(command,**kwargs)
        with patch.object(phase.subprocess,'check_output',side_effect=changed):
            with self.assertRaisesRegex(RuntimeError,'retained_library_changed'):self.physics()

    def test_root_compilation_file_outside_the_protocol_cannot_change(self):
        original=phase.subprocess.check_output;calls=0
        def changed(command,**kwargs):
            nonlocal calls
            raw=original(command,**kwargs)
            if 'ls-tree' in command:
                calls+=1
                if calls==2:raw+=b'100644 blob '+b'0'*40+b'\tunit-only-added-compiled-source.cpp\n'
            return raw
        with patch.object(phase.subprocess,'check_output',side_effect=changed):
            with self.assertRaisesRegex(RuntimeError,'root_compilation_changed'):self.physics()

    def test_retained_phase_queue_contains_exactly_two_hundred_heterogeneous_conditions(self):
        groups=batch.partitions(canonical_complete=True)
        ids=[i for label,ordinal,values in groups for i in values]
        self.assertEqual(len(groups),20);self.assertEqual(len(ids),len(set(ids)))
        self.assertEqual(set(ids),phase.all_ids()-phase.canonical_ids())
        self.assertTrue(all(label=='heterogeneous' for label,_,_ in groups))

    def test_missing_phase_is_still_refused_before_heterogeneous_execution(self):
        selected=next(iter(phase.all_ids()-phase.canonical_ids()))
        with patch.object(phase,'admit',side_effect=AssertionError('admission_should_not_run')):
            with self.assertRaisesRegex(RuntimeError,'requires_real_canonical_phase'):
                phase.require_phase(self.source,phase.CANONICAL_ROOT,self.data,selected,None,self.seal)

    def test_cli_phase_is_not_duplicated_in_the_initial_context(self):
        path=self.data/'Seals/not-an-admitted-phase/pointer.archive.json'
        args=SimpleNamespace(canonical_phase_pointer=path,root_commit=phase.CANONICAL_ROOT)
        sample=batch.initial_context_arguments(args)
        self.assertIsNone(sample.canonical_phase_pointer)
        self.assertIn(sample.condition_id,phase.canonical_ids())
        self.assertEqual(args.canonical_phase_pointer,path)

    def test_unverified_phase_stops_before_batch_output_or_reservation(self):
        path=self.data/'Seals/not-an-admitted-phase/pointer.archive.json'
        args=SimpleNamespace(canonical_phase_pointer=path,root_commit=phase.CANONICAL_ROOT)
        context=SimpleNamespace(source=self.source,data=self.data,seal=self.seal)
        with patch.object(phase,'admit',side_effect=RuntimeError('actual_phase_admission_failed')) as check:
            with self.assertRaisesRegex(RuntimeError,'actual_phase_admission_failed'):
                batch.run(args,context,None)
            check.assert_called_once_with(self.source,phase.CANONICAL_ROOT,self.data,path,self.seal)

    def test_overlapping_recovery_and_full_phase_inputs_are_refused(self):
        args=SimpleNamespace(canonical_phase_pointer=Path('phase'),recovery_analysis_pointer=Path('recovery'))
        with self.assertRaisesRegex(RuntimeError,'conflicting_retained_inputs'):batch.run(args,None,None)


if __name__=='__main__':unittest.main(verbosity=2)
