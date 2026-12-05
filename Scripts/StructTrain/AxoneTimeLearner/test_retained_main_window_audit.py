"""Check header scope against actual retained inputs; never synthesize Native proof."""
import copy,json,socket,sys,unittest
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import retained_main_window_audit as a
class ActualRetainedScope(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert socket.gethostname().upper()=='AQUA3060'
        sdk=Path(r'C:\Projects\nmsdk-axone-sdks\63e99adf');base='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/retained-main-continuation-v1/'
        cls.condition=json.loads((sdk/(base+'axone_span100_c1000pf_ns_canonical_b128.json')).read_bytes())
        cls.partial=json.loads(Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Experiments\retained-main-p6-225-000-01\result.json').read_bytes())
    def setUp(self):
        c=self.condition
        self.study=dict(kind='axone_retained_main_p6_continuation_observation',schema_version=1,id=c['id'],complete=True,classification_evaluated=True,
            training_repeated=False,calibration_repeated=False,original_native_execution_verified=False,dynamic_checkpoint=False,classifier_accepted=False,
            original_runtime_uncertainty_preserved=True,index=copy.deepcopy(c['windows']),actual_source_presentations=len(c['windows']),
            complete_sample_windows=len(c['windows']),original_native_manifest_sha256=c['original_native_pointer']['manifest_sha256'],
            partial_analysis_manifest_sha256=c['partial_analysis_pointer']['manifest_sha256'],cold_target_replay_equals_original_test0=True)
    def check(self):a.validate_scope(self.study,self.condition,self.partial)
    def test_header_fixture_preserves_original_unknown_scope(self):self.check()
    def reject(self,key,value):
        self.study[key]=value
        with self.assertRaises(ValueError):self.check()
    def test_no_promoted_original_native(self):self.reject('original_native_execution_verified',True)
    def test_no_training(self):self.reject('training_repeated',True)
    def test_no_calibration(self):self.reject('calibration_repeated',True)
    def test_no_checkpoint(self):self.reject('dynamic_checkpoint',True)
    def test_no_accepted_classifier(self):self.reject('classifier_accepted',True)
    def test_no_missing_window(self):self.study['index'].pop();self.assertRaises(ValueError,self.check)
    def test_no_wrong_order(self):self.study['index'].reverse();self.assertRaises(ValueError,self.check)
    def test_no_changed_original_manifest(self):self.reject('original_native_manifest_sha256','0'*64)
    def test_no_unverified_replay_claim(self):self.reject('cold_target_replay_equals_original_test0',False)
    def test_event_packets_keep_right_censoring(self):
        rows=[dict(x=v)for v in(0.,1.,1.,0.,1.)]
        self.assertEqual(a.packets(rows,'x'),[dict(onset_tick=1,end_tick=3,peak=1,right_censored=False),dict(onset_tick=4,end_tick=4,peak=1,right_censored=True)])
    def test_boolean_counts_only(self):
        with self.assertRaises(ValueError):a.counts([dict(target=1,hit=False,target_outside_spikes=0)])
if __name__=='__main__':unittest.main()
