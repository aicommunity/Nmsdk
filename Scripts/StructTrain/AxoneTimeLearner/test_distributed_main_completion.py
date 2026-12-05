"""Pure catalog declarations only; synthetic rows never become Native evidence."""
import copy,importlib.util,json,sys,tempfile,unittest
from pathlib import Path
sys.dont_write_bytecode=True;sys.path[:0]=[str(Path(__file__).resolve().parent),r'C:\Projects\nmsdk-axone-sdks\20be1689\Scripts\StructTrain\AxoneTimeLearner',r'C:\Projects\nmsdk-axone-sdks\20be1689']
import distributed_main_completion as c
OLD=[229,233,230,230,225,223,229,228,228,228]

def catalog():
    ids=c.universe();rows=[]
    for i,name in enumerate(ids):
        windows=283;row=dict(case_id=name,span_ms=c.span(name),complete_numeric_observations=True,classifier_accepted_before_test=False,
            diagnostic_evaluation=True,source_training_complete=True,source_training_native_execution_verified=True,training_parent_provenance='direct_training_v1',
            actual_windows=windows,actual_samples=windows*30001,calibration=dict(confirmed=False,state='NoMeasuredGap',threshold=1.),
            independent_counts=dict(TP=0,FN=1,FP=0,TN=256),historical_counts=dict(TP=0,FN=1,FP=0,TN=7),references={})
        if i<10:row.update(evidence_kind='retained_composite',original_root_commit=c.ORIGINAL,continuation_root_commit=c.TAIL,
            original_native_execution_verified=False,composite_native_execution_verified=False,new_tail_native_execution_verified=True,
            original_runtime_uncertainty_preserved=True,quantities=dict(original_windows=OLD[i],new_windows=283-OLD[i]))
        else:row.update(evidence_kind='direct_main',compiled_root_commit=c.MAIN,original_native_execution_verified=True,group_ordinal=i//10,execution_node='AQUA3060')
        rows.append(row)
    return dict(kind=c.KIND,schema_version=1,analysis_complete=True,evaluation_matrix_complete=True,models_executed_by_reader=False,
        training_repeated=False,original_g00_repeated=False,complete_original_runtime_attestation=False,original_runtime_uncertainty_preserved=True,cases=rows,
        groups=[dict(group_ordinal=i,execution_node='AQUA3060',cases=ids[i*10:(i+1)*10],all_owned_jobs_closed=True)for i in range(1,26)])

def split():
    name=c.universe()[0];old=[dict(id='cal'+str(i),phase='Characterization')for i in range(17)]+[dict(id='test'+str(i),phase='independent_Test')for i in range(212)]
    ledger=[]
    for row in old:
        entry=dict(id=row['id'])
        for field,artifact in [('raw_sha256','trace'),('observation_sha256','observation'),('physical_sha256','physical')]:
            digest=c.sha((row['id']+artifact).encode());row[field]=digest;entry[artifact]=dict(raw_sha256=digest)
        ledger.append(entry)
    ledger.sort(key=lambda r:r['id'])
    new=[dict(id='new'+str(i),phase='new',corpus_id='input'+str(i))for i in range(54)]
    condition=dict(id=name,windows=new,original_runtime_root=c.ORIGINAL,training_repeated=False,calibration_repeated=False,complete_old_windows_repeated=False,
        original_native_execution_verified=False,classifier_accepted=False,completed_prefix_windows=229,maximum_new_presentations=54,threshold=1.,completed_calibration_windows=17,completed_test_windows=212)
    partial=dict(case_id=name,checked_windows=old,derived_window_ledger=ledger,missing_windows=copy.deepcopy(new),analysis_complete=True,
        numeric_identity_audit_complete=True,native_execution_verified=False,complete_test_attested=False,classification_attested=False,
        original_runtime_provenance_status_unchanged=True,actual_windows=229,actual_samples=229*30001,calibration=dict(confirmed=False,state='NoMeasuredGap',threshold=1.))
    tail=dict(case_id=name,checked_new_windows=copy.deepcopy(new),analysis_complete=True,new_native_execution_verified=True,original_native_execution_verified=False,
        composite_native_execution_verified=False,classifier_accepted=False,diagnostic_evaluation=True,sample_audit_complete=True,classification_counts_computed=True,
        new_windows=54,composite_windows=283,new_samples=54*30001,composite_samples=283*30001,independent_counts=dict(TP=0,FN=1,FP=0,TN=256))
    return condition,partial,tail

class CatalogScope(unittest.TestCase):
    def test_exact250_direct_and10_explicit_composites_are_supported(self):c.inventory(catalog())
    def reject(self,change):
        value=catalog();change(value)
        with self.assertRaises((ValueError,KeyError)):c.inventory(value)
    def test_old_native_cannot_be_promoted(self):
        self.reject(lambda v:v['cases'][0].update(original_native_execution_verified=True))
        self.reject(lambda v:v.update(complete_original_runtime_attestation=True))
    def test_composite_cannot_be_renamed_to_a_direct_native(self):self.reject(lambda v:v['cases'][0].update(evidence_kind='direct_main'))
    def test_unknown_original_runtime_cannot_be_silently_removed(self):self.reject(lambda v:v.update(original_runtime_uncertainty_preserved=False))
    def test_partial_or_duplicated_universe_cannot_be_complete(self):
        self.reject(lambda v:v['cases'].pop());self.reject(lambda v:v['cases'].__setitem__(11,copy.deepcopy(v['cases'][10])))
    def test_missing_group_and_unclosed_jobs_are_rejected(self):
        self.reject(lambda v:v['groups'].pop());self.reject(lambda v:v['groups'][0].update(all_owned_jobs_closed=False))
    def test_no_gap_parent_cannot_become_accepted_classifier(self):self.reject(lambda v:v['cases'][0].update(classifier_accepted_before_test=True,diagnostic_evaluation=False))
    def test_wrong_compiled_kernel_or_duration_is_rejected(self):
        self.reject(lambda v:v['cases'][10].update(compiled_root_commit=c.ORIGINAL));self.reject(lambda v:v['cases'][10].update(span_ms=50))
        self.reject(lambda v:v['cases'][10].update(group_ordinal=2))
    def test_actual_samples_and_both_confusion_partitions_are_required(self):
        self.reject(lambda v:v['cases'][10].update(actual_samples=1))
        self.reject(lambda v:v['cases'][10]['independent_counts'].update(TN=255))
        self.reject(lambda v:v['cases'][10]['historical_counts'].update(TN=6))
    def test_boolean_schema_and_unknown_training_provenance_are_rejected(self):
        self.reject(lambda v:v.update(schema_version=True));self.reject(lambda v:v['cases'][10].update(training_parent_provenance='invented'))
    def test_sealer_keeps_legacy_negative_analysis_and_rejects_promoted_catalog(self):
        spec=importlib.util.spec_from_file_location('catalog237_output_seal',Path(__file__).with_name('Seal-Server15Attempt.py'));seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
        tmp=tempfile.TemporaryDirectory(prefix='axone-catalog-terminal237-');folder=Path(tmp.name)
        try:
            (folder/'result.json').write_text(json.dumps(dict(kind='axone_local_feedback_m4_control_analysis',analysis_complete=False)))
            self.assertFalse(seal.terminal(folder,'analysis')['analysis_complete'])
            value=catalog();value['complete_original_runtime_attestation']=True;(folder/'result.json').write_text(json.dumps(value))
            with self.assertRaises(ValueError):seal.terminal(folder,'analysis')
        finally:
            assert folder.resolve().parent==Path(tempfile.gettempdir()).resolve()and folder.name.startswith('axone-catalog-terminal237-')and not folder.is_junction()
            tmp.cleanup()
    def test_full283_partition_keeps_original_runtime_false(self):
        condition,partial,tail=split();self.assertNotIn('phase',partial['derived_window_ledger'][0])
        self.assertNotEqual([r['id']for r in partial['checked_windows']],[r['id']for r in partial['derived_window_ledger']])
        r=c.partition(condition,partial,tail);self.assertEqual((r['original_windows'],r['new_windows']),(229,54))
        for artifact in ('trace','observation','physical'):
            changed=copy.deepcopy(partial);changed['derived_window_ledger'][0][artifact]['raw_sha256']='0'*64
            with self.assertRaises(ValueError):c.original_prefix(condition,changed)
        for variant in ('duplicate','missing','chronology'):
            changed=copy.deepcopy(partial)
            if variant=='duplicate':changed['derived_window_ledger'][1]=copy.deepcopy(changed['derived_window_ledger'][0])
            elif variant=='missing':changed['derived_window_ledger'].pop()
            else:changed['checked_windows'].reverse()
            with self.assertRaises(ValueError):c.original_prefix(condition,changed)
    def test_repeated_dropped_or_reordered_missing_windows_are_rejected(self):
        for variant in ('duplicate','dropped','order','runtime','samples'):
            condition,partial,tail=split()
            if variant=='duplicate':tail['checked_new_windows'][0]['id']='cal0'
            elif variant=='dropped':tail['checked_new_windows'].pop()
            elif variant=='order':tail['checked_new_windows'].reverse()
            elif variant=='runtime':tail['original_native_execution_verified']=True
            else:tail['new_samples']-=1
            with self.assertRaises(ValueError):c.partition(condition,partial,tail)

if __name__=='__main__':unittest.main()
