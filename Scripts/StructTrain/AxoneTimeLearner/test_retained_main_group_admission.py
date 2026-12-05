"""Read the real frozen ten-tail declaration; exercise no group or model."""
import copy,json,sys,unittest
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import retained_main_group_admission as a
import retained_main_runtime_contract as c
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\63e99adf')
class FrozenTailGroupScope(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recipe=json.loads((SDK/a.INDEX).read_bytes());assert len(cls.recipe['configurations'])==10
    def test_all_ten_actual_missing_tail_cases(self):
        for r in self.recipe['configurations']:a.recipe_valid(self.recipe,c.PREFIX+Path(r['workspace_path']).stem)
    def test_an_original_main_native_cannot_be_substituted(self):
        r=self.recipe['configurations'][0]
        with self.assertRaises(ValueError):a.recipe_valid(self.recipe,'P6Main/AxoneMainEvaluation.ImportsCalibratesAndEvaluatesDeclaredOutcome/'+Path(r['workspace_path']).stem)
    def test_training_case_cannot_be_substituted(self):
        with self.assertRaises(ValueError):a.recipe_valid(self.recipe,'P4Main/AxoneMainStudy.TrainAndExportDeclaredCondition/fixture')
    def test_wrong_window_count(self):
        v=copy.deepcopy(self.recipe);v['total_new_presentations']+=1
        with self.assertRaises(ValueError):a.recipe_valid(v,c.PREFIX+Path(v['configurations'][0]['workspace_path']).stem)
    def test_omitted_tail(self):
        v=copy.deepcopy(self.recipe);v['configurations'].pop()
        with self.assertRaises(ValueError):a.recipe_valid(v,c.PREFIX+Path(v['configurations'][0]['workspace_path']).stem)
    def test_duplicate_tail(self):
        v=copy.deepcopy(self.recipe);v['configurations'][-1]=v['configurations'][0]
        with self.assertRaises(ValueError):a.recipe_valid(v,c.PREFIX+Path(v['configurations'][0]['workspace_path']).stem)
    def test_old_metadata_recipe_is_not_a_tail_protocol(self):
        v=json.loads((SDK/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P6-retained-main-continuation-admission-v1.json').read_bytes())
        with self.assertRaises(ValueError):a.recipe_valid(v,c.PREFIX+'fixture')
    def test_real_backend_eight_input_boundary(self):
        sys.path.insert(0,str(SDK))
        from Scripts.StructTrain.TimeLearner.native_gate import supported_specification
        # A declaration-shape fixture only; no output, admission, Native, or
        # process result is created. Paths and input bytes are not asserted real.
        inputs=[dict(name='fixture'+str(i),path=str(Path('E:/fixture')/(str(i)+'.json')),bytes=1,sha256='a'*64)for i in range(8)]
        spec=dict(kind='timelearner_native_test_gate',schema_version=8,runtime_manifest='E:/fixture/runtime.json',source_root=str(SDK),
            expected_test_ids=[c.PREFIX+'fixture'],maximum_wall_seconds=19580,asan_options='',cooperative_runtime_capture=True,
            process_limits=dict(memory_bytes=1024**3,maximum_processes=8),worker_lock='C:/Projects/nmsdk-axone-control/fixture.lock',
            artifact_directories={},data_inputs=inputs)
        self.assertTrue(supported_specification(spec));spec['data_inputs']=[*inputs,dict(inputs[0],name='fixture8',path='E:/fixture/8.json')]
        self.assertFalse(supported_specification(spec))

if __name__=='__main__':unittest.main()
