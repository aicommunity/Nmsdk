from pathlib import Path
import json,os,sys
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import sys,json,subprocess,datetime
B=Path('/home/user/Nmsdk-experiments');sys.path.insert(0,str(B/'operators/split-output-archive-55405cc0632a-20261202'))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
O=B/'readbacks/classic-ns-geometry8-native-eval-jump12-20261202';terminal=json.loads((O/'terminal.json').read_bytes());assert terminal['result']==file_record(O/'result.json');q=json.loads((O/'result.json').read_bytes());case=q['cases'][0];rows=[]
for phase in case['phases']:
 for key in ('native_terminal','physical_DATA','native_execution','run_manifest'):
  if key in phase:assert file_record(Path(phase[key]['path']))==phase[key],(phase['phase'],key)
 if 'counts'in phase:
  native=Path(phase['native_execution']['path']);execution=json.loads(native.read_bytes());assert execution['execution']=='completed'
  group=native.parent.parent/'process/contained';state=inspect(group);assert state['all_processes_closed']
  rows.append(dict(phase=phase['phase'],counts=phase['counts'],threshold=phase['threshold'],model_revision=phase['model_revision'],complete_windows=phase['complete_windows'],all_processes_closed=state['all_processes_closed'],closure_reason=state['reason']))
unit=subprocess.check_output(['systemctl','--user','show','timelearner-classic-ns-geometry8-native-eval-jump12-20261202','-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True);assert 'MainPID=0'in unit
N=B/'readbacks/Jump12-physical-before-history-native10-20261202';build={}
for f in [N/'failure.json',N/'snapshot/configure-result.json',N/'snapshot/compile-result.json']:
 if f.is_file():build[str(f.relative_to(N))]=json.loads(f.read_bytes())
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),result=file_record(O/'result.json'),terminal=file_record(O/'terminal.json'),owner=file_record(O/'owner.json'),rows=rows,unit=unit,all_referenced_file_bytes_checked=True,full_independent_primary_reader=False,build=build)))
'''
r=remote('geometry8-final-bindings-and-closure','12',s,timeout=55);(T/'tl-geometry8-final-bindings-and-closure-20261202.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r,ensure_ascii=False))
