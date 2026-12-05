"""Source fixtures only: provenance flags cannot be promoted by a P7 binding."""
import copy,sys,unittest
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import retained_p7_parent as p
from test_distributed_main_completion import split
from test_robustness_distributed_handoff import reference

def fixture():
    condition,partial,tail=split();name=condition['id'];original=dict(id=name,frequency_hz=20000,training_binding=dict(training_complete=True,
        native_pointer=dict(manifest_sha256='1'*64),analysis_pointer=dict(manifest_sha256='2'*64)))
    lock=dict(training_complete=True,training_native_execution_verified=True,calibration_complete=False,classifier_accepted_before_test=False,
        diagnostic_evaluation=True,threshold=1.,identity=dict(frequency_hz=20000,tree_sha256='3'*64,receiver_sha256='4'*64),
        parent_native_manifest_sha256='1'*64,parent_analysis_manifest_sha256='2'*64)
    archive=dict(kind='axone_network_archive',training_attested=False,dynamic_checkpoint=False,physical_identity=copy.deepcopy(lock['identity']),
        lineage=dict(run_id=name,parent_training_manifest_sha256='1'*64,parent_training_analysis_sha256='2'*64))
    study=dict(kind='axone_retained_main_p6_continuation_observation',complete=True,id=name,original_native_execution_verified=False)
    return [condition,original,partial,tail,lock,archive,dict(frequency_hz=20000),study]

def declaration():
    artifacts={k:dict(data_relative_path='fixture/'+k,encoding='identity',stored_bytes=1,stored_sha256='5'*64,raw_bytes=1,raw_sha256='5'*64)
        for k in ('evaluation_archive','pre_test_lock','evaluation_corpus','evaluation_native_study','evaluation_analysis_result',
            'continuation_configuration','original_configuration','copied_partial_analysis','partial_analysis_result','evaluation_native_result')}
    pointers={k:dict(archive_relative='Seals/fixture-'+k+'/pointer.archive.json',bytes=500,sha256=str(i+1)*64,manifest_sha256=str(i+1)*64)for i,k in enumerate(p.REFS)}
    return p.binding(dict(summary=dict(case_id=p.c.universe()[0]),artifacts=artifacts,pointers=pointers),reference())

class RetainedParent(unittest.TestCase):
    def test_01_real_document_shapes_keep_283_windows_and_diagnostic_role(self):
        result=p.semantic(*fixture());self.assertEqual(result['quantities']['complete_windows'],283)
        self.assertIs(result['classifier_accepted'],False);self.assertIs(result['training_native_execution_verified'],True)
    def test_02_old_unknown_cannot_be_promoted(self):
        for index,field in [(2,'native_execution_verified'),(3,'original_native_execution_verified'),(3,'composite_native_execution_verified'),(7,'original_native_execution_verified')]:
            values=fixture();values[index][field]=True
            with self.assertRaises(ValueError):p.semantic(*values)
    def test_03_tail_and_lock_cannot_promote_classifier(self):
        for index,field in [(3,'classifier_accepted'),(4,'classifier_accepted_before_test')]:
            values=fixture();values[index][field]=True
            with self.assertRaises(ValueError):p.semantic(*values)
    def test_04_threshold_and_calibration_cannot_change(self):
        for field,value in [('threshold',.5),('calibration_complete',True),('diagnostic_evaluation',False)]:
            values=fixture();values[4][field]=value
            with self.assertRaises(ValueError):p.semantic(*values)
    def test_05_different_frequencies_are_rejected(self):
        for index in (1,6):
            values=fixture();values[index]['frequency_hz']=40000
            with self.assertRaises(ValueError):p.semantic(*values)
    def test_06_archive_cannot_change_graph_or_claim_dynamic_checkpoint(self):
        for field,value in [('physical_identity',{}),('dynamic_checkpoint',True),('training_attested',True)]:
            values=fixture();values[5][field]=value
            with self.assertRaises(ValueError):p.semantic(*values)
    def test_07_original_training_capture_is_separate_and_must_match(self):
        values=fixture();values[4]['training_native_execution_verified']=False
        with self.assertRaises(ValueError):p.semantic(*values)
        values=fixture();values[1]['training_binding']['training_complete']=False
        with self.assertRaises(ValueError):p.semantic(*values)
    def test_08_original_training_pointer_cannot_be_substituted(self):
        values=fixture();values[1]['training_binding']['native_pointer']['manifest_sha256']='6'*64
        with self.assertRaises(ValueError):p.semantic(*values)
    def test_09_missing_or_overlapping_new_windows_are_rejected(self):
        for mode in ('missing','overlap'):
            values=fixture()
            if mode=='missing':values[3]['checked_new_windows'].pop()
            else:values[3]['checked_new_windows'][0]['id']='cal0'
            with self.assertRaises(ValueError):p.semantic(*values)
    def test_10_binding_names_the_captured_tail_and_preserves_original_false(self):
        value=declaration();self.assertIsNone(p.shape(value));e=value['retained_parent_evidence']
        self.assertEqual(value['evaluation_native_pointer'],e['pointers']['tail_native_pointer'])
        self.assertNotEqual(value['evaluation_native_pointer'],e['pointers']['original_native_pointer'])
        self.assertIs(e['composite_native_execution_verified'],False)
    def test_11_schema_case_and_family_cannot_expand_finite_scope(self):
        for change in (dict(schema_version=True),dict(model_id='unrelated'),dict(source_family='P5'),dict(span_ms=200)):
            value=declaration();value.update(change)
            with self.assertRaises(ValueError):p.shape(value)
    def test_12_catalog_shape_cannot_promote_original_attestation(self):
        value=declaration();value['retained_parent_evidence']['completed_main_catalog']['complete_original_runtime_attestation']=True
        with self.assertRaises(ValueError):p.shape(value)
    def test_13_old_pointer_cannot_replace_the_new_tail(self):
        value=declaration();value['evaluation_native_pointer']=value['retained_parent_evidence']['pointers']['original_native_pointer']
        with self.assertRaises(ValueError):p.shape(value)
    def test_14_tail_capture_and_original_uncertainty_are_both_mandatory(self):
        for field,value in [('original_runtime_uncertainty_preserved',False),('new_tail_native_execution_verified',False),('original_native_execution_verified',True)]:
            changed=declaration();changed['retained_parent_evidence'][field]=value
            with self.assertRaises(ValueError):p.shape(changed)

if __name__=='__main__':unittest.main()
