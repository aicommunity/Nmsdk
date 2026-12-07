from tl_remote_api_20261130 import *
import concurrent.futures
s11=r'''from pathlib import Path
import json,sys
B=Path('/home/user/timelearner-refactor');O=B/'readbacks/Elder-quota-Classic-Rs-pair-actual-recognition-20261130-r4';D=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner')/O.name;sys.path.insert(0,str(B/'operators/fleet-workspace-466-20261130'));from Scripts.StructTrain.TimeLearner.contained_process import inspect
r={n:json.loads((O/n).read_bytes())for n in ['owner.json','failure.json','terminal.json']if(O/n).is_file()};r['closed_phases']={p.name:json.loads(p.read_bytes())for p in O.glob('*-result.json')};r['native_groups']={p.parent.parent.parent.name:inspect(p.parent)for p in D.glob('*/process/contained/request.json')};print(json.dumps(r))
'''
s14=r'''from pathlib import Path
import json,sys
B=Path('C:/Projects/TimeLearnerWorker');O=B/'jobs/win14-nsgen-platform-and-cap32-20261130-r2';sys.path.insert(0,str(B/'source-generated-catalogue-20261130'));from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();r={n:json.loads((O/n).read_bytes())for n in ['owner.json','failure.json','terminal.json','progress.json']if(O/n).is_file()};r['live']=live(api,k,r['owner.json']);r['closed_cases']={}
for p in B.glob('jobs/'+O.name+'-*-cap*'):
 if(p/'terminal.json').is_file():
  s=json.loads((p/'train/native/train_stopped_summary.json').read_bytes());r['closed_cases'][p.name]=dict(terminal=json.loads((p/'terminal.json').read_bytes()),parameters=s['parameters'],model_revision=s.get('actual_model_revision',s.get('model_revision')),reason=s['reason'],counters=s['composite_counters']if'composite_counters'in s else s.get('counters'),terminal_event=s.get('terminal_event'))
print(json.dumps(r))
'''
s4=r'''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/Ns-Gen-rejected-basin-waveforms-analysis4-20261130');print(json.dumps(dict(records={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json','owner.json']if(O/n).is_file()},figures=len(list((O/'figures').glob('*.png'))))))
'''
s8=r'''from pathlib import Path
import json,sys
B=Path('D:/Projects/TimeLearnerWorker');O=B/'controls/M40-six-Ns-original-Train-primary-Win8-archive-20261130-r2';sys.path.insert(0,str(B/'source-large-observation-calibration-20261130'));from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();r={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json','owner.json']if(O/n).is_file()};r['live']=live(api,k,r['owner.json']);r['closed_cases']={p.name:json.loads(p.read_bytes())for p in O.glob('*-closed.json')};print(json.dumps(r))
'''
jobs={'Elder-real-pair-r4':('11','python3',s11),'Win14-cap32-results':('14','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe',s14),'Worker4-rejected-waves':('4','python3',s4),'Win8-Ns-primary-r2':('8','C:/Python313/python.exe',s8)}
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as e:
 fs={e.submit(remote,k,v[0],v[2],py=v[1]):k for k,v in jobs.items()}
 for f in concurrent.futures.as_completed(fs):
  k=fs[f];v=f.result();print(k,json.dumps({a:b for a,b in v.items()if a not in ['closed_cases','native_groups','closed_phases']})[:1500]);print(k,'closed_cases',list(v.get('closed_cases',{})),'closed phases',list(v.get('closed_phases',{})),'native',[(k,x.get('all_processes_closed'))for k,x in v.get('native_groups',{}).items()])
