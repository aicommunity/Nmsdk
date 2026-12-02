"""Whole-scope completion and recovery boundaries; no scientific model calls."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
import run_robustness_group_matrix as p


class MatrixResume(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups = [dict(kind='axone_robustness_native_group_declaration',schema_version=1,
            runtime_execution_allowed=False,id=f'group{i:04d}',ordinal=i,resource_profile=p.g.plan.PROFILE,
            tasks=[dict(case_id=f'case{i*10+j:05d}') for j in range(10)]) for i in range(1674)]
        cls.index = dict(kind='axone_robustness_native_group_plan_index',schema_version=1,
            runtime_execution_allowed=False,scope=p.g.native.FULL,model_count=310,source_task_count=16740,
            group_count=1674,groups=list(range(1674)))
        cls.accepted = {g['id']:{r['case_id']:dict(raw_readback_verified=True,native_replayed=False)
            for r in g['tasks']} for g in cls.groups}

    def test_01_full_plan_has_16740_unique_cases(self):
        self.assertEqual(len(p.whole_plan(self.index,lambda i:self.groups[i])),1674)
    def test_02_subset_cannot_be_a_complete_plan(self):
        with self.assertRaises(ValueError):p.whole_plan(dict(self.index,groups=self.index['groups'][:-1]),lambda i:self.groups[i])
    def test_03_declared_task_count_cannot_shrink(self):
        with self.assertRaises(ValueError):p.whole_plan(dict(self.index,source_task_count=10),lambda i:self.groups[i])
    def test_04_cross_group_duplicate_is_rejected(self):
        def load(i):
            value=deepcopy(self.groups[i])
            if i==1:value['tasks'][0]['case_id']='case00009'
            return value
        with self.assertRaises(ValueError):p.whole_plan(self.index,load)
    def test_05_reordered_groups_are_rejected(self):
        with self.assertRaises(ValueError):p.whole_plan(dict(self.index,groups=list(reversed(self.index['groups']))),lambda i:self.groups[i])
    def test_06_last_group_cannot_be_partial(self):
        def load(i):return dict(self.groups[i],tasks=self.groups[i]['tasks'][:-1]) if i==1673 else self.groups[i]
        with self.assertRaises(ValueError):p.whole_plan(self.index,load)
    def test_07_engineering_scope_cannot_complete_full_matrix(self):
        with self.assertRaises(ValueError):p.whole_plan(dict(self.index,scope='engineering-single-parent-v1'),lambda i:self.groups[i])
    def test_08_unknown_group_evidence_is_rejected(self):
        with self.assertRaises(ValueError):p.complete_matrix(self.groups,{'unknown':{}})
    def test_09_full_verified_scope_can_complete_P7(self):
        self.assertTrue(p.complete_matrix(self.groups,self.accepted))
    def test_10_one_missing_group_is_incomplete(self):
        value=dict(self.accepted);value.pop('group1673')
        self.assertFalse(p.complete_matrix(self.groups,value))
    def test_11_one_missing_reader_is_rejected(self):
        value={'group0000':dict(self.accepted['group0000'])};value['group0000'].pop('case00000')
        with self.assertRaises(ValueError):p.complete_matrix(self.groups,value)
    def test_12_green_checkpoint_without_raw_readback_is_rejected(self):
        value=deepcopy({'group0000':self.accepted['group0000']});value['group0000']['case00000']['raw_readback_verified']=False
        with self.assertRaises(ValueError):p.complete_matrix(self.groups,value)
    def test_13_replayed_native_is_not_accepted(self):
        value=deepcopy({'group0000':self.accepted['group0000']});value['group0000']['case00000']['native_replayed']=True
        with self.assertRaises(ValueError):p.complete_matrix(self.groups,value)
    def test_14_reader_from_another_group_is_rejected(self):
        with self.assertRaises(ValueError):p.complete_matrix(self.groups,{'group0000':self.accepted['group0001']})
    def test_15_dynamic_module_dependencies_are_excluded_from_comparison(self):
        self.assertEqual(p.resume.comparable({'reader_dependencies':[1],'waveform':2}),{'waveform':2})
    def test_16_changed_waveform_is_not_excluded(self):
        self.assertNotEqual(p.resume.comparable({'waveform':1}),p.resume.comparable({'waveform':2}))
    def test_17_original_reader_namespace_cannot_be_overwritten(self):
        with self.assertRaises(ValueError):p.resume.recovery_names({'ids':{}},1)
    def test_18_boolean_is_not_a_recovery_number(self):
        with self.assertRaises(ValueError):p.resume.recovery_names({'ids':{}},True)
    def test_19_recovery_preserves_original_native_attempt(self):
        root='a'*40;s={'ids':p.g.names(root,self.groups[0])}
        name,readers=p.resume.recovery_names(s,2)
        self.assertTrue(name.endswith('group0000-reader-recovery-02'))
        self.assertEqual(readers['case00000'],s['ids']['cases']['case00000']+'-analysis-02')
    def test_20_partial_native_work_is_not_fresh(self):
        with tempfile.TemporaryDirectory() as temporary:
            data=Path(temporary);root='a'*40;ids=p.g.names(root,self.groups[0])
            (data/'NativeChecks'/ids['cases']['case00000']).mkdir(parents=True)
            x=SimpleNamespace(data=data,group=self.groups[0])
            with self.assertRaisesRegex(ValueError,'partial_native_no_automatic_replay'):p.resume.disposition(x,root)
    def test_21_truly_unused_group_is_fresh(self):
        with tempfile.TemporaryDirectory() as temporary:
            data=Path(temporary);x=SimpleNamespace(data=data,group=self.groups[0],rows={})
            with patch.object(p.g.claims,'REGISTRY',data/'claims'):
                self.assertEqual(p.resume.disposition(x,'a'*40)['action'],'fresh')
    def test_22_claim_blocks_replay_even_without_native_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            data=Path(temporary);registry=data/'claims';(registry/'existing-key').mkdir(parents=True)
            x=SimpleNamespace(data=data,source=data,group=self.groups[0],rows={'case':{'condition':{}}})
            with (patch.object(p.g.claims,'REGISTRY',registry),patch.object(p.g.claims,'registry',return_value=registry),
                  patch.object(p.g.claims,'identity',return_value=('existing-key',{})),patch.object(p.g.claims,'from_source',return_value={})):
                with self.assertRaisesRegex(ValueError,'claimed_native_no_automatic_replay'):p.resume.disposition(x,'b'*40)
    def test_23_changed_request_stops_before_source_or_reservations(self):
        with tempfile.TemporaryDirectory() as temporary:
            path=Path(temporary)/'request.json';path.write_bytes(b'{}')
            with patch.object(p.g,'context',side_effect=AssertionError('unexpected source access')):
                with self.assertRaisesRegex(ValueError,'immutable_owned_request'):p.read_request(path,'0'*64,'kind')
    def test_24_missing_cli_arguments_do_not_take_shared_lock(self):
        with patch.object(sys,'argv',['matrix']),patch.object(p.g,'exclusive_dispatch',side_effect=AssertionError('unexpected lock')):
            with self.assertRaisesRegex(ValueError,'complete_matrix_arguments'):p.main()
    def test_25_conflicting_owned_roles_are_rejected(self):
        with patch.object(sys,'argv',['matrix','--worker-request','a','--reader-request','b']):
            with self.assertRaisesRegex(ValueError,'one_owned_role'):p.main()
    def test_26_pure_reader_failure_does_not_create_output(self):
        reader=p.resume.reader_module(Path(__file__).resolve().parents[3])
        with tempfile.TemporaryDirectory() as temporary:
            data=Path(temporary);seal=SimpleNamespace(root_identity=lambda *a:(data,{},None))
            with patch.object(reader,'native_case',side_effect=ValueError('bad native')):
                with self.assertRaisesRegex(ValueError,'bad native'):reader.readback(data,data/'pointer',seal)
            self.assertEqual(list(data.iterdir()),[])
    def test_27_readback_wrapper_preserves_failure_in_fresh_analysis(self):
        reader=p.resume.reader_module(Path(__file__).resolve().parents[3])
        with tempfile.TemporaryDirectory() as temporary:
            data=Path(temporary);(data/'Experiments').mkdir();output=data/'Experiments'/'failed'
            seal=SimpleNamespace(root_identity=lambda *a:(data,{},None))
            with patch.object(reader,'readback',side_effect=ValueError('retained failure')):
                self.assertEqual(reader.analyze(data,data/'pointer',seal,output),1)
            self.assertIn('retained failure',(output/'result.json').read_text())
    def test_28_boolean_schema_is_not_accepted(self):
        with self.assertRaises(ValueError):p.whole_plan(dict(self.index,schema_version=True),lambda i:self.groups[i])


if __name__ == '__main__':unittest.main()
