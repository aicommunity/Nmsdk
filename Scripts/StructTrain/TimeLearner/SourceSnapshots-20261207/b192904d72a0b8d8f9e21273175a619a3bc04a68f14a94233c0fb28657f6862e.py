from pathlib import Path
import ctypes as C,json,sys,time
c=Path(sys.argv[1]);q=json.loads((c/'specification.json').read_bytes());sys.path.insert(0,q['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.physical_data_projection import project_file
k=C.WinDLL('kernel32');k.GetCurrentProcess.restype=C.c_void_p;k.SetPriorityClass.argtypes=[C.c_void_p,C.c_ulong];assert k.SetPriorityClass(k.GetCurrentProcess(),0x4000)
_source_snapshot(Path(q['actor']),q['source_root']);out=Path(q['output']);source=Path('C:/Projects/TimeLearnerWorker/jobs/classic-n0-length4-cap8-dp17/train/native/train_stopped_state.json');start=time.monotonic()
result=project_file(source,out/'physical-model-DATA.json',expected_bytes=1037366786,expected_sha256='40ccc972552c0f5064944f097d66618a1d17d9a8f024c401942c21775396aea9',maximum_source_bytes=4*1024**3,maximum_output_bytes=128*1024**2)
assert result['model_revision']==q['model_revision'] and result['native_import_verified']is False and result['training_certificate_transferred']is False
(out/'physical-projection.json').write_text(json.dumps(result,indent=2)+'\n');_source_snapshot(Path(q['actor']),q['source_root']);(out/'projection-result.json').write_text(json.dumps(dict(kind='timelearner_Classic_cap8_physical_projection_completed',schema_version=1,source_training_job=q['source_training_job'],projection=result,source_original_training_outcome='budget_exhausted',no_Train_or_Test=True,seconds=time.monotonic()-start,scientific_verdict=None),indent=2)+'\n')
