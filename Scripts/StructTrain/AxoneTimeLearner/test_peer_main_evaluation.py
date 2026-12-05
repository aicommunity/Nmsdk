"""Read real frozen plans/reviews; scheduling proposals never execute models."""
import copy,json,sys,unittest
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import peer_main_evaluation as p
import peer_main_group_admission as group
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');CTL=Path(r'C:\Projects\nmsdk-axone-control')
def read(path):return json.loads(Path(path).read_bytes())
class RealUnstartedPlan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original=read(SDK/(p.BASE+'P6/main-matrix-26x10-v1/plan.json'))
        cls.review=read(CTL/'main-p6-timeout-technical-review-225-01/technical-review.json');cls.plan=p.declaration(cls.original,cls.review)
        cls.group=cls.plan['groups'][0];cls.case=cls.group['condition_ids'][0]
        cls.record=read(SDK/(p.BASE+'P6/main-axone-evaluation-index.json'))['configurations'][cls.case]
        cls.config=read(SDK/cls.record['workspace_path'])
    def test_exact_250_cases_and_all_five_spans(self):
        ids=[i for g in self.plan['groups']for i in g['condition_ids']]
        self.assertEqual(len(ids),len(set(ids)));self.assertEqual(len(ids),250)
        self.assertFalse(set(ids)&set(self.plan['original_first_group_excluded']))
        self.assertEqual({i.split('_')[1]for i in ids},{'span25','span50','span100','span200','span480'})
    def test_original_first_group_stays_scientifically_incomplete(self):
        self.assertFalse(self.plan['original_first_group_scientific_evaluation_complete']);self.assertTrue(self.plan['original_runtime_uncertainty_preserved'])
    def test_success_review_cannot_be_substituted(self):
        v=copy.deepcopy(self.review);v['kind']='axone_main_evaluation_first_group_review'
        with self.assertRaises(ValueError):p.declaration(self.original,v)
    def test_original_native_not_promoted(self):
        v=copy.deepcopy(self.review);v['original_native_provenance_unknown']=False
        with self.assertRaises(ValueError):p.declaration(self.original,v)
    def condition(self,**changes):
        state=dict(permanent_claim_exists=False,native_output_exists=False,execution_receipt_exists=False);state.update(changes)
        return p.condition(self.config,self.record,self.group,10,self.review,self.plan['original_first_group_excluded'],state)
    def test_only_wall_limit_changes(self):
        v=self.condition();expected=copy.deepcopy(self.config['execution_limits']);expected['maximum_wall_seconds']=86400
        self.assertEqual(v['execution_limits'],expected);self.assertEqual(v['training_binding'],self.config['training_binding'])
        self.assertEqual(v['corpus_record'],self.config['corpus_record']);self.assertEqual(v['source_condition_record'],self.config['source_condition_record'])
    def test_existing_claim_never_released(self):
        with self.assertRaises(ValueError):self.condition(permanent_claim_exists=True)
    def test_existing_native_never_repeated(self):
        with self.assertRaises(ValueError):self.condition(native_output_exists=True)
    def test_existing_receipt_never_repeated(self):
        with self.assertRaises(ValueError):self.condition(execution_receipt_exists=True)
    def state(self):return dict(exclusive_handoff_verified=True,busy_nodes=[],groups={str(i):'not_started'for i in range(1,26)})
    def test_three_distinct_first_groups(self):
        rows=p.select(self.plan,self.state(),{n:True for n in p.NODES})
        self.assertEqual([r['group_ordinal']for r in rows],[1,2,3]);self.assertEqual(len({r['execution_node']for r in rows}),3)
        self.assertTrue(all(r['execution_authorized']is False for r in rows))
    def test_missing_peer_does_not_block_another_ready_host(self):
        rows=p.select(self.plan,self.state(),{'AQUA3060':True});self.assertEqual(len(rows),1);self.assertEqual(rows[0]['group_ordinal'],1)
    def test_busy_node_not_overcommitted(self):
        state=self.state();state['busy_nodes']=['AQUA3060'];rows=p.select(self.plan,state,{n:True for n in p.NODES})
        self.assertEqual(len(rows),2);self.assertNotIn('AQUA3060',[r['execution_node']for r in rows])
    def test_missing_handoff_blocks_proposals(self):
        state=self.state();state['exclusive_handoff_verified']=False
        with self.assertRaises(ValueError):p.select(self.plan,state,{n:True for n in p.NODES})
    def test_closed_failed_and_indeterminate_groups_are_not_repeated(self):
        state=self.state();state['groups'].update({'1':'closed','2':'failed','3':'indeterminate'})
        self.assertEqual([r['group_ordinal']for r in p.select(self.plan,state,{n:True for n in p.NODES})],[4,5,6])
    def test_old_0af_attempt_name_not_used(self):
        self.assertEqual(p.label(10),'peer-main-b80d969b-010-01')
        with self.assertRaises(ValueError):p.label(0)
    def test_changed_corpus_rejected_by_exact_condition(self):
        value=self.condition();value['corpus_record']['canonical_lf_sha256']='0'*64
        with self.assertRaises(ValueError):p.condition_valid(value,self.config,self.record,self.group,10,self.review,self.plan['original_first_group_excluded'])

class ActualGroupIndex(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.index=read(SDK/group.INDEX);cls.ids=sorted(cls.index['configurations'])
    def test_all_250_declared_first_executions_allowed_by_recipe(self):
        for case in self.ids[10:]:group.recipe_valid(self.index,p.PREFIX+case)
    def test_all_original_ten_native_cases_rejected(self):
        for case in self.ids[:10]:
            with self.assertRaises(ValueError):group.recipe_valid(self.index,p.PREFIX+case)
    def test_unknown_case_rejected(self):
        with self.assertRaises(ValueError):group.recipe_valid(self.index,p.PREFIX+'unknown')
    def test_training_test_rejected(self):
        with self.assertRaises(ValueError):group.recipe_valid(self.index,'P4Main/AxoneMainStudy.TrainAndExportDeclaredCondition/'+self.ids[10])
    def test_missing_original_case_rejected(self):
        v=copy.deepcopy(self.index);v['configurations'].pop(self.ids[-1])
        with self.assertRaises(ValueError):group.recipe_valid(v,p.PREFIX+self.ids[10])

class NativeContractScope(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original=read(SDK/(p.BASE+'P6/main-matrix-26x10-v1/plan.json'))
        cls.review=read(CTL/'main-p6-timeout-technical-review-225-01/technical-review.json');cls.plan=p.declaration(cls.original,cls.review)
        cls.group=cls.plan['groups'][0];cls.case=cls.group['condition_ids'][0]
        cls.record=read(SDK/(p.BASE+'P6/main-axone-evaluation-index.json'))['configurations'][cls.case]
        cls.config=read(SDK/cls.record['workspace_path'])
    def contract(self):
        declaration=p.condition(self.config,self.record,self.group,10,self.review,self.plan['original_first_group_excluded'],
            dict(permanent_claim_exists=False,native_output_exists=False,execution_receipt_exists=False))
        value=dict(kind='axone_peer_main_native_contract',schema_version=1,compiled_root_commit=p.ROOT,
            runtime_profile='main_peers',protocol_id=p.PROFILE,execution_node='MINIPC',case_id=self.case,attempt_id=p.label(10),
            expected_test_ids=[p.PREFIX+self.case],execution_limits=copy.deepcopy(declaration['execution_limits']),
            condition_record=self.record,training_binding=self.config['training_binding'],training_repeated=False,native_retries_allowed=False,
            maximum_parallel_native_workers=10,producer_root_commit='a'*40,runtime_fingerprint='b'*64,
            producer_records=[dict(workspace_path='Scripts/StructTrain/AxoneTimeLearner/'+n,canonical_lf_bytes=1,canonical_lf_sha256='c'*64)for n in p.PRODUCERS])
        return value,declaration
    def validate(self,value,declaration):p.contract_valid(value,self.config,declaration,self.review,self.plan['original_first_group_excluded'])
    def test_contract_uses_original_inputs_and_new_wall(self):v,d=self.contract();self.validate(v,d)
    def test_no_training_in_native_contract(self):
        v,d=self.contract();v['training_repeated']=True
        with self.assertRaises(ValueError):self.validate(v,d)
    def test_no_source_only_retry(self):
        v,d=self.contract();v['attempt_id']='peer-main-b80d969b-010-02'
        with self.assertRaises(ValueError):self.validate(v,d)
    def test_no_memory_cap_change(self):
        v,d=self.contract();v['execution_limits']['maximum_memory_bytes']=2*1024**3
        with self.assertRaises(ValueError):self.validate(v,d)
    def test_frozen_timeout_config_not_edited(self):
        v,d=self.contract();d['original_execution_limits']['maximum_wall_seconds']=86400
        with self.assertRaises(ValueError):self.validate(v,d)

class RealTransportSource(unittest.TestCase):
    def test_old_real_timeout_cannot_be_a_new_peer_native(self):
        sys.path.insert(0,str(SDK));import peer_main_transport_audit as audit
        folder=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\NativeChecks\ae-0af2f8e0-000-01')
        self.assertTrue((folder/'native-gate/process/result.json').is_file())
        with self.assertRaisesRegex(ValueError,'transport_real_native_scope'):audit.audit(folder,{},SDK,{})
    def test_actual_cpp33_declaration_includes_every_frozen_reader_dependency(self):
        recipe=read(SDK/(p.BASE+'protocols/P6-main-peer-host-admission-v1.json'))
        records={r['workspace_path']:r for r in recipe['source_records']}
        for name in ('Analyze-Server15MainEvaluation.py','main_evaluation_lineage.py','main_evaluation_audit.py',
            'main_training_audit.py','native_input_bundle.py','Seal-Server15Attempt.py'):
            path='Scripts/StructTrain/AxoneTimeLearner/'+name
            self.assertEqual(p.reference_record((SDK/path).read_bytes(),path),records[path])
        index=read(SDK/(p.BASE+'P6/main-axone-evaluation-index.json'))
        for r in index['configurations'].values():self.assertEqual(records[r['workspace_path']],r)
    def test_shared_adapter_cannot_masquerade_as_a_peer_on_authority(self):
        import socket
        from shared_archive_reader import SharedArchiveReader
        self.assertEqual(socket.gethostname().upper(),'AQUA3060')
        with self.assertRaisesRegex(ValueError,'shared_reader_actual_peer'):SharedArchiveReader(Path('E:/'),None,None)


if __name__=='__main__':unittest.main()
