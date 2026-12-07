from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import sys,json,hashlib,datetime
B=Path('/home/user/Nmsdk-experiments');A=B/'operators/frozen-cadence-91d2b4f25720-20261201';sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.native_gate import supported_specification
S=Path('/home/user/Nmsdk-operators/observer-recorded-phase-Pulse0d-20261130');P=Path('/home/user/timelearner-refactor/readbacks/Jump12-observer-profiles-sdk-20261130/Test_PulseLib_StorageComponents-runtime.json');r=json.loads(P.read_bytes())
verify_runtime(r);assert source_closure(S)==r['source_closure']
tests={}
for path in ['Tests/Integration/Libraries/Test_PulseLib_NativeObserverCost.cpp','Tests/Integration/Libraries/Test_PulseLib_ModelIdentity.cpp','Libraries/Nmsdk-PulseLib/Core/TimeLearner/ModelIdentity.cpp']:
 f=S/path;tests[path]=dict(record=file_record(f),text=f.read_text()if path.startswith('Tests/')else None)
spec=dict(kind='timelearner_native_test_gate',schema_version=6,runtime_manifest=str(P),source_root=str(S),expected_test_ids=['NativeObserverMembership.ChildRenameAndRestoreRefreshTheActualIdentity'],maximum_wall_seconds=7200,asan_options='',cooperative_runtime_capture=True,process_limits=dict(memory_bytes=4*1024**3,tasks=128),data_inputs=[],artifact_directories={})
assert supported_specification(spec)
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),runtime=file_record(P),source_closure=r['source_closure'],runtime_fingerprint=r['runtime_fingerprint'],loader_environment=r['loader_environment'],files=tests,schema6_supported=True,new_Native_calls=0)))
'''
v=remote('observer-baseline-functional-inputs-20261202','12',s,timeout=60)
(T/'tl-observer-baseline-functional-inputs-20261202.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps({k:x for k,x in v.items()if k!='files'},ensure_ascii=False))
