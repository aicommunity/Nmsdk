from tl_remote_api_20261130 import *
import concurrent.futures
jobs={
 'win8-archive11-observed':('8',r'''from pathlib import Path
import json,sys
B=Path('D:/Projects/TimeLearnerWorker');sys.path.insert(0,str(B/'source-large-observation-calibration-20261130'));from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
C=B/'controls/classicns-psi10-m40-win8-primary-20261130';r={n:json.loads((C/n).read_bytes())for n in ['terminal.json','owner.json','failure.json']if(C/n).is_file()};a,k=_kernel();r['kernel_live']=live(a,k,r['owner.json'])if 'owner.json'in r else None;print(json.dumps(r))
''','C:/Python313/python.exe'),
 'worker4-original-archive-reader':('4',r'''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/Jump12-ClassicRsGen-archived-Train-native-audit4-20261130');print(json.dumps({n:json.loads((O/n).read_bytes())for n in ['terminal.json','owner.json','failure.json']if(O/n).is_file()}))
''')}
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:
 futures={ex.submit(remote,k,*v):k for k,v in jobs.items()}
 for f in concurrent.futures.as_completed(futures):
  try:r=f.result();print(futures[f],json.dumps(r)[:2200])
  except Exception as e:print(str(e))
