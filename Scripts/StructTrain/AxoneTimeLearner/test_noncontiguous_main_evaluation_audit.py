"""Policy fault fixtures; only test20 reads the already rejected original bytes."""
import copy,hashlib,importlib.util,json,math,sys,unittest
from pathlib import Path
import noncontiguous_main_evaluation_audit as a
import noncontiguous_analysis_archive as archive

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def plan():
    corpus=dict(target=dict(id='target'),calibration_foils=[dict(id='calfoil'+str(i))for i in range(16)],
        independent_test_foils=[dict(id='foil'+str(i))for i in range(256)],historical_matrix=[dict(id='hist'+str(i))for i in range(8)])
    calibration=dict(external_observation_index=[dict(id='cal'+str(i),purpose='Characterization')for i in range(17)])
    return a.window_plan(corpus,calibration)

def candidates():return [row['id']for row in plan()[:214]]

class Codec:
    @staticmethod
    def equal(left,right):return math.isfinite(left)and math.isfinite(right)and abs(left-right)<=32*sys.float_info.epsilon*max(1.,abs(left),abs(right))

def document():
    # Metadata schema fixture. It contains no sample arrays or Native evidence.
    all_plan=plan();selected,missing=a.retained_selection(all_plan,candidates())
    checked=[dict(id=row['id'],phase=row['phase'],begin=0.,end=1.5)for row in selected]
    next(row for row in checked if row['id']=='test183')['begin']=3.0001
    next(row for row in checked if row['id']=='test191')['begin']=3.0001
    ledger=[dict(id=row['id'],trace=dict(a.REJECTED_TRACES.get(row['id'],dict(raw_bytes=1,raw_sha256='0'*64))))for row in all_plan[:214]]
    return dict(kind=archive.KIND,schema_version=2,finished=True,analysis_complete=True,original_failure_preserved=True,
        model_executed=False,new_training=False,new_calibration=False,native_execution_verified=False,complete_test_attested=False,
        classification_attested=False,new_native_execution_authorized=False,missing_samples_reconstructed=False,
        case_id=archive.CASE,original_runtime_root='b80d969ba8fdd93227673bb6a48047aa28b70c42',
        numeric_identity_audit_complete=True,original_runtime_provenance_status_unchanged=True,original_window_order_preserved=True,
        ledger_reconstruction_declared=True,actual_windows=212,actual_samples=212*30001,progress_windows=212,candidate_windows=212,
        original_indexed_windows=214,original_complete_sample_windows=214,original_actual_source_presentations=215,
        checked_windows=checked,derived_window_ledger=ledger,missing_windows=[dict(id=row['id'],phase=row['phase'])for row in missing],
        rejected_windows=[dict(id=name,**spec,model_window_repeated=False,native_observation_substituted_for_CSV=False)for name,spec in a.REJECTED_TRACES.items()],
        clock_gaps=[dict(before=before,after=after,skipped_original_windows=1,previous_end=1.5,next_begin=3.0001,missing_samples_reconstructed=False)for before,after in (('test181','test183'),('test189','test191'))],
        calibration=dict(confirmed=False,threshold=1.),original_process=dict(all_processes_closed=True,execution='process_error',returncode=1))

class Selection(unittest.TestCase):
    def test_01_all214_candidates_yield212_auditable_and71_unaccepted(self):
        selected,missing=a.retained_selection(plan(),candidates());self.assertEqual(len(selected),212);self.assertEqual(len(missing),71)
    def test_02_original_prefix_policy_still_refuses_a_gap(self):
        old=load('noncontig273_original_prefix',Path(r'C:\Projects\nmsdk-axone-control\partial-p6-source225\partial_main_evaluation_audit.py'))
        with self.assertRaises(ValueError):old.retained_prefix(plan(),[name for name in candidates()if name!='test182'])
    def test_03_packet_storage_order_does_not_change_original_window_order(self):
        self.assertEqual(a.retained_selection(plan(),candidates()),a.retained_selection(plan(),list(reversed(candidates()))))
    def test_04_missing_first_calibration_window_is_rejected(self):
        with self.assertRaises(ValueError):a.retained_selection(plan(),candidates()[1:])
    def test_05_missing_last_calibration_window_is_rejected(self):
        with self.assertRaises(ValueError):a.retained_selection(plan(),[name for name in candidates()if name!='cal16'])
    def test_06_original_Test_clock_origin_is_required(self):
        with self.assertRaises(ValueError):a.retained_selection(plan(),[name for name in candidates()if name!='test0'])
    def test_07_unknown_window_is_rejected(self):
        with self.assertRaises(ValueError):a.retained_selection(plan(),candidates()+['invented'])
    def test_08_declared_damaged_packet_cannot_disappear_silently(self):
        with self.assertRaises(ValueError):a.retained_selection(plan(),[name for name in candidates()if name!='test182'])
    def test_09_duplicate_packet_is_rejected(self):
        with self.assertRaises(ValueError):a.retained_selection(plan(),candidates()+['test181'])
    def test_10_even_all_files_cannot_promote_the_rejected_window(self):
        selected,missing=a.retained_selection(plan(),[row['id']for row in plan()]);self.assertEqual(len(selected),281);self.assertEqual([row['id']for row in missing],['test182','test190'])
    def test_11_original_zero_clock_origin_is_accepted(self):a.check_clock(0.,None,0,Codec)
    def test_12_nonzero_initial_clock_is_rejected(self):
        with self.assertRaises(ValueError):a.check_clock(1.,None,0,Codec)
    def test_13_adjacent_window_keeps_original_one_tick_step(self):a.check_clock(1.50005,1.5,0,Codec)
    def test_14_known_missing_window_requires_its_full_declared_duration(self):a.check_clock(3.0001,1.5,1,Codec)
    def test_15_a_gap_cannot_be_collapsed_into_an_adjacent_step(self):
        with self.assertRaises(ValueError):a.check_clock(1.50005,1.5,1,Codec)
    def test_16_negative_or_boolean_gap_count_is_rejected(self):
        for value in (-1,True):
            with self.subTest(value=value),self.assertRaises(ValueError):a.check_clock(3.0001,1.5,value,Codec)
    def test_17_nonfinite_gap_clock_is_rejected(self):
        with self.assertRaises(ValueError):a.check_clock(float('nan'),1.5,1,Codec)
    def test_18_changed_rejected_bytes_are_not_an_authorized_exclusion(self):
        with self.assertRaises(ValueError):a.identify_rejected_trace('test182',b'changed',dict(a.REJECTED_TRACES['test182']))
    def test_19_missing_windows_keep_original_plan_order(self):
        _,missing=a.retained_selection(plan(),candidates());self.assertEqual(missing[0]['id'],'test182');self.assertEqual(missing[1]['id'],'test190');self.assertEqual(missing[2]['id'],'test197');self.assertEqual(missing[-1]['id'],'target-replay')
    def test_20_actual_rejected_payload_is_exactly_the_forensic_signature(self):
        sdk=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');path=sdk/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalStudy.py'
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),'6d949508c96569f1c724e9ac5c9e276c6660e61511c7be69d8402a759d2f6150')
        codec=load('noncontig273_actual_codec',path)
        folder=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\NativeChecks\peer-main-b80d969b-062-01\native-gate\native\AxoneMainEvaluation')/archive.CASE
        study=json.loads((folder/'study.json').read_bytes())
        for name in a.REJECTED_TRACES:
            record=next(row for row in study['artifacts']if row['path']==name+'.csv.zlib')
            proof=a.identify_rejected_trace(name,codec.payload(folder,record),record)
            self.assertFalse(proof['model_window_repeated']);self.assertFalse(proof['native_observation_substituted_for_CSV'])

class Archive(unittest.TestCase):
    def test_21_partial_schema_is_never_a_scientific_verdict(self):
        result=archive.validate(document());self.assertTrue(result['analysis_complete']);self.assertIsNone(result['scientific_verdict'])
    def test_22_runtime_Test_and_classification_promotions_are_rejected(self):
        for field in ('model_executed','new_training','new_calibration','native_execution_verified','complete_test_attested','classification_attested','new_native_execution_authorized','missing_samples_reconstructed'):
            value=document();value[field]=True
            with self.subTest(field=field),self.assertRaises(ValueError):archive.validate(value)
    def test_23_complete_window_and_sample_counts_are_bound(self):
        for field,changed in (('actual_windows',214),('actual_samples',212*30001+1),('original_complete_sample_windows',213)):
            value=document();value[field]=changed
            with self.subTest(field=field),self.assertRaises(ValueError):archive.validate(value)
    def test_24_a_valid_window_cannot_be_omitted_from_the_retained_ledger(self):
        value=document();value['checked_windows'].pop()
        with self.assertRaises(ValueError):archive.validate(value)
    def test_25_the_rejected_CSV_hash_is_bound(self):
        value=document();value['rejected_windows'][0]['raw_sha256']='0'*64
        with self.assertRaises(ValueError):archive.validate(value)
    def test_26_archived_gap_is_bound_to_actual_checked_window_clocks(self):
        value=document();value['clock_gaps'][0]['next_begin']=1.50005
        with self.assertRaises(ValueError):archive.validate(value)
    def test_27_rejected_window_stays_in_missing_inventory(self):
        value=document();value['missing_windows']=value['missing_windows'][1:]
        with self.assertRaises(ValueError):archive.validate(value)
    def test_28_original_prefix_schema_is_not_rewritten(self):
        value=document();value['kind']='axone_retained_partial_window_numeric_identity_audit'
        with self.assertRaises(ValueError):archive.validate(value)
    def test_29_failed_analysis_remains_sealable_as_failed(self):
        value=document();value.update(analysis_complete=False,error='deliberate metadata fault fixture')
        self.assertFalse(archive.validate(value)['analysis_complete'])
    def test_30_a_failure_cannot_promote_original_Native(self):
        value=document();value.update(analysis_complete=False,error='deliberate metadata fault fixture',native_execution_verified=True)
        with self.assertRaises(ValueError):archive.validate(value)

if __name__=='__main__':unittest.main()
