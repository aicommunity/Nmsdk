"""Python routing and permanent identities only; fixtures never admit Native."""
import copy,importlib.util,json,os,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import bind_robustness_batches as b
import distributed_main_completion as c
import retained_p7_parent as p
import robustness_primary_claim as claims
import robustness_native_contract as native
from robustness_batch_reader import declaration as batch_declaration
from test_retained_p7_parent import declaration
from test_robustness_primary_claim import fixture as claim_fixture
from test_robustness_distributed_handoff import reference
from test_distributed_main_completion import catalog
SOURCE=Path(os.environ['AXONE_READER_SOURCE_ROOT'])

def claim_inputs():
    condition,_=claim_fixture();parent=declaration();name=parent['model_id']
    condition.update(id=name+'__batch000',model_id=name)
    return condition,parent

class RetainedIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.inputs=b.source_inputs(SOURCE)
    def test_01_schema2_declares_all54_whole_batches(self):
        value=declaration();files=b.declaration_files([value],self.inputs,b.ENGINEERING)
        index=json.loads(files[b.OUTPUT+'index.json']);self.assertEqual(index['task_count'],54)
        self.assertIs(index['native_resource_admission_complete'],False)
    def test_02_every_schema2_batch_keeps_diagnostic_role_and_original_inventory(self):
        value=declaration();files=b.declaration_files([value],self.inputs,b.ENGINEERING);source=self.inputs[100]
        for i in range(54):
            condition=json.loads(files[b.OUTPUT+'conditions/'+value['model_id']+f'__batch{i:03d}.json'])
            self.assertTrue(batch_declaration(condition,value,source['plan'],source['partition'],source['corpus'],dict(classifier_accepted_before_test=False,diagnostic_evaluation=True)))
    def test_03_schema2_cannot_expand_to_other_family_or_duration(self):
        for change in (dict(source_family='P5'),dict(span_ms=200)):
            value=declaration();value.update(change)
            with self.assertRaises(ValueError):b.declaration_files([value],self.inputs,b.ENGINEERING)
    def test_04_legacy_declaration_still_works(self):
        value=declaration();legacy={k:value[k]for k in('kind','model_id','source_family','span_ms','classifier_accepted_before_test')};legacy['schema_version']=1
        self.assertEqual(json.loads(b.declaration_files([legacy],self.inputs,b.ENGINEERING)[b.OUTPUT+'index.json'])['task_count'],54)
    def test_05_continuation_does_not_create_new_primary_identity(self):
        condition,parent=claim_inputs();legacy=copy.deepcopy(parent);legacy.update(schema_version=1,evaluation_native_pointer=copy.deepcopy(parent['retained_parent_evidence']['pointers']['original_native_pointer']))
        legacy.pop('retained_parent_evidence');legacy.pop('evidence_kind')
        self.assertEqual(claims.identity(condition,parent),claims.identity(condition,legacy))
    def test_06_tail_pointer_or_analysis_reseal_cannot_release_a_claim(self):
        condition,parent=claim_inputs();changed=copy.deepcopy(parent);ref=changed['retained_parent_evidence']['pointers']['tail_native_pointer'];ref['manifest_sha256']='a'*64
        changed['evaluation_native_pointer']=copy.deepcopy(ref)
        self.assertEqual(claims.identity(condition,parent),claims.identity(condition,changed))
    def test_07_diagnostic_classifier_cannot_be_promoted_in_claim(self):
        condition,parent=claim_inputs();parent['classifier_accepted_before_test']=True
        with self.assertRaises(ValueError):claims.identity(condition,parent)
    def test_08_unclosed_actual_owner_gate_precedes_catalog_pointer_access(self):
        with patch.object(c,'prerequisites',side_effect=ValueError('distributed_main_completion_full_main_queue_not_closed')),patch.object(c,'pointer')as pointer:
            with self.assertRaisesRegex(ValueError,'full_main_queue_not_closed'):c.handoff(Path('unused'),reference(),None,None)
            pointer.assert_not_called()
    def test_09_catalog_cannot_omit_actual_closed_control_records(self):
        value=catalog();value['control_records']=[]
        with patch.object(c,'prerequisites',return_value=(None,None,[c.CTL/'authority/result.json',c.CTL/'retained/result.json'])),patch.object(c,'pointer',return_value=dict(attempt_relative='fixture')),patch.object(c,'member',return_value=Path('fixture')),patch.object(c,'read',return_value=value),patch.object(c,'record',return_value=dict(bytes=10,sha256='a'*64)):
            with self.assertRaisesRegex(ValueError,'exact_closed_authoritative_controls'):c.handoff(Path('unused'),reference(),None,None)
    def test_10_catalog_row_requires_exact_four_pointer_binding(self):
        value=catalog();parent=declaration();pointers=parent['retained_parent_evidence']['pointers'];value['cases'][0]['references']=copy.deepcopy(pointers)
        self.assertEqual(p.catalog_case(value,parent['model_id'],pointers)['case_id'],parent['model_id'])
        changed=copy.deepcopy(pointers);changed['original_native_pointer']['sha256']='f'*64
        with self.assertRaisesRegex(ValueError,'selected_catalog_parent'):p.catalog_case(value,parent['model_id'],changed)
    def test_11_parent_reader_uses_typed_composite_route_not_legacy_main_native(self):
        spec=importlib.util.spec_from_file_location('retained241_parent_reader',Path(__file__).with_name('Analyze-Server15RobustnessBatch.py'));reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
        with patch.object(p,'admit',return_value=('lock','archive','parents'))as admit,patch.object(reader.h,'native_case')as legacy:
            self.assertEqual(reader.parent(Path('unused'),declaration(),{},None,None),('lock','archive','parents'));admit.assert_called_once();legacy.assert_not_called()
    def test_12_typed_dependencies_and_all_five_corpora_are_registered(self):
        self.assertIn(b.h.SCRIPTS+'retained_p7_parent.py',native.OWN);self.assertIn('Tests/Integration/Support/AxoneRetainedP7ParentPlan.h',native.OWN)
        for span in b.SPANS:self.assertIn(b.h.BASE+f'P6/main-inputs-v1/span{span}_f20000.json',native.OWN)

if __name__=='__main__':unittest.main()
