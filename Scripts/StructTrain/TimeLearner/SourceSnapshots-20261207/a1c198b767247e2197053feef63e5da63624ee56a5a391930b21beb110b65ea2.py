from tl_remote_api_20261130 import *
import concurrent.futures
s8=r'''from pathlib import Path
import json,sys
B=Path('D:/Projects/TimeLearnerWorker');C=B/'controls/branchns-psi10-m40-win8-diagnostic-recognition-20261130';sys.path.insert(0,str(B/'source-large-observation-calibration-20261130'));from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
r={n:json.loads((C/n).read_bytes())for n in ['owner.json','failure.json','controller-terminal.json','conversion-closed.json','baseline-closed.json']if(C/n).is_file()};a,k=_kernel();r['kernel_live']=live(a,k,r['owner.json'])if 'owner.json'in r else None;print(json.dumps(r))
'''
s4=r'''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/M40-ClassicNsPSI10-independent-Soma-LT-gallery4-20261130');print(json.dumps({n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json','owner.json']if(O/n).is_file()}))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'win8-branch12-phase-after-admission','8',s8,py='C:/Python313/python.exe'):'Win8',e.submit(remote,'worker4-gallery11-observed','4',s4):'Worker4'}
 for f in concurrent.futures.as_completed(fs):print(fs[f],json.dumps(f.result())[:2800])
