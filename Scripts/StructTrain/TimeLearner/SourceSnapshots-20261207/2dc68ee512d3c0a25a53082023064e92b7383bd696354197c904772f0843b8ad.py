from tl_remote_api_20261130 import *
import concurrent.futures
jobs={
'Elder-r3':('11','python3',r'''from pathlib import Path
import json,subprocess
B=Path('/home/user/timelearner-refactor');names=['Elder-quota-Classic-Rs-pair-actual-recognition-20261130-r3','Elder-quota-Classic-Rs-pair-actual-recognition-20261130-r2'];r={}
for n in names:
 O=B/'readbacks'/n;r[n]=dict(exists=O.exists(),records={f:json.loads((O/f).read_bytes())for f in ['owner.json','terminal.json','failure.json']if(O/f).is_file()},unit=subprocess.check_output(['systemctl','--user','show','timelearner-'+n+'.service','-p','LoadState','-p','MainPID','-p','ActiveState','-p','SubState'],text=True))
print(json.dumps(r))
'''),
'Win8-archive-r2':('8','C:/Python313/python.exe',r'''from pathlib import Path
import json,sys
B=Path('D:/Projects/TimeLearnerWorker');sys.path.insert(0,str(B/'source-large-observation-calibration-20261130'));from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();r={}
for n in ['M40-six-Ns-original-Train-primary-Win8-archive-20261130-r2','M40-six-Ns-original-Train-primary-Win8-archive-20261130']:
 C=B/'controls'/n;r[n]=dict(exists=C.exists(),records={f:json.loads((C/f).read_bytes())for f in ['owner.json','terminal.json','failure.json']if(C/f).is_file()},live=(live(api,k,json.loads((C/'owner.json').read_bytes()))if(C/'owner.json').is_file()else False))
print(json.dumps(r))
'''),
'Worker4-gallery12':('4','python3',r'''from pathlib import Path
import json,subprocess
O=Path('/home/user/Nmsdk-experiments/readbacks/M40-BranchNsPSI10-independent-Soma-LT-gallery4-20261130');print(json.dumps({f:json.loads((O/f).read_bytes())for f in ['owner.json','terminal.json','failure.json']if(O/f).is_file()}))
''')}
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as e:
 fs={e.submit(remote,k,v[0],v[2],py=v[1]):k for k,v in jobs.items()}
 for f in concurrent.futures.as_completed(fs):print(fs[f],json.dumps(f.result())[:3500])
