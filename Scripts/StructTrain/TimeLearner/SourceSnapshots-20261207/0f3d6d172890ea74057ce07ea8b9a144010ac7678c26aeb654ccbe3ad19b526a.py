from tl_remote_api_20261130 import *
import concurrent.futures
sW=r'''from pathlib import Path
import json,sys
B=Path(BASE);A=Path(ACTOR);sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
O=B/'controls'/JOB;api,k=_kernel();r={n:json.loads((O/n).read_bytes())for n in ['owner.json','controller-terminal.json','failure.json','conversion-closed.json','baseline-closed.json','threshold-closed.json','confirmation-closed.json','frozen-test-closed.json']if(O/n).is_file()};r['owner_live']=live(api,k,r['owner.json'])if'owner.json'in r else False;print(json.dumps(r))
'''
s11=r'''from pathlib import Path
import json,sys
B=Path('/home/user/timelearner-refactor');O=B/'readbacks/Elder-quota-Classic-Rs-pair-actual-recognition-20261130-r4';D=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner')/O.name;sys.path.insert(0,str(B/'operators/fleet-workspace-466-20261130'));from Scripts.StructTrain.TimeLearner.contained_process import inspect
r={n:json.loads((O/n).read_bytes())for n in ['owner.json','failure.json','terminal.json']if(O/n).is_file()};r['closed_phases']={p.name:json.loads(p.read_bytes())for p in O.glob('*-result.json')};r['native_groups']={p.parent.parent.parent.name:inspect(p.parent)for p in D.glob('*/process/contained/request.json')};r['completed_trial_files']={p.name:len(list((p/'native').glob('trial-*.json')))for p in D.iterdir()if p.is_dir()};print(json.dumps(r))
'''
s17=r'''from pathlib import Path
import json,sys
B=Path('/media/user/Data/TimeLearnerRefactor');O=B/'readbacks/stockgen-ns-classic-geometry2-m40-20261130';sys.path.insert(0,str(B/'operators/matrix-python-guard89-0a0d-20261129'));from Scripts.StructTrain.TimeLearner.contained_process import inspect
r={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json','preflight-accepted.json']if(O/n).is_file()};r['native']=inspect(O/'train/process/contained')if(O/'train/process/contained/request.json').is_file()else None;print(json.dumps(r))
'''
sAudit='from pathlib import Path\nimport json\nO=Path(PATH)\nprint(json.dumps(dict(records={n:json.loads((O/n).read_bytes())for n in ["terminal.json","failure.json","owner.json"]if(O/n).is_file()},closed_case_results=[p.name for p in O.glob("*/result.json")]+[p.name for p in O.glob("*-result.json")],result=(json.loads((O/"result.json").read_bytes())if(O/"result.json").is_file()else None))))\n'
jobs={'Win14-Branch-cap32':('14','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe',sW.replace('BASE',repr('C:/Projects/TimeLearnerWorker')).replace('ACTOR',repr('C:/Projects/TimeLearnerWorker/source-generated-catalogue-20261130')).replace('JOB',repr('branch-nsgen-cap32-win14-actual-test-20261130'))),'Win8-Branch-geometry2':('8','C:/Python313/python.exe',sW.replace('BASE',repr('D:/Projects/TimeLearnerWorker')).replace('ACTOR',repr('D:/Projects/TimeLearnerWorker/source-large-observation-calibration-20261130')).replace('JOB',repr('branch-nsgen-geometry2-win8-actual-test-20261130'))),'Elder-old-pair':('11','python3',s11),'M40-Classic-geometry2':('17','python3',s17),'Jump12-pair-data-audit':('12','python3',sAudit.replace('PATH',repr('/home/user/Nmsdk-experiments/readbacks/Jump12-ClassicNs-baseline-geometry2-pair-full-audit-20261130'))),'Worker4-Ns-archive-replay':('4','python3',sAudit.replace('PATH',repr('/home/user/Nmsdk-experiments/readbacks/M40-six-Ns-original-Train-and-shared-SDK-independent-replay4-20261130')))}
with concurrent.futures.ThreadPoolExecutor(max_workers=6)as e:
 fs={e.submit(remote,'next-cycle-'+k,*[v[0],v[2]],py=v[1]):k for k,v in jobs.items()}
 for f in concurrent.futures.as_completed(fs):
  k=fs[f];v=f.result();term=v.get('controller-terminal.json',v.get('terminal.json',v.get('records',{}).get('terminal.json')));err=v.get('failure.json',v.get('records',{}).get('failure.json'));print(k,dict(terminal_execution=term.get('execution')if term else None,failure=err.get('reason')if err else None,owner_live=v.get('owner_live'),closed_phases=list(v.get('closed_phases',{})),closed_cases=v.get('closed_case_results'),trial_files=v.get('completed_trial_files')))
