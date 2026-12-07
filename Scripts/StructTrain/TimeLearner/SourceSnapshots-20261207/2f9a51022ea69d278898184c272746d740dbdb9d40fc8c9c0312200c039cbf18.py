from tl_remote_api_20261130 import *
import concurrent.futures
s4=r'''from pathlib import Path
import json
p=Path('/home/user/Nmsdk-experiments/readbacks/Matched-Ns-six-algorithm-residuals-analysis4-20261130/result.json');v=json.loads(p.read_bytes());print(json.dumps(dict(record=dict(path=str(p),size=p.stat().st_size,sha256=__import__('hashlib').sha256(p.read_bytes()).hexdigest()),result=v)))
'''
s8=r'''from pathlib import Path
import sys,json
B=Path('D:/Projects/TimeLearnerWorker');C=B/'controls/branchns-psi10-m40-win8-diagnostic-recognition-20261130';sys.path.insert(0,str(B/'source-large-observation-calibration-20261130'));from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
r={n:json.loads((C/n).read_bytes())for n in ['owner.json','controller-terminal.json','failure.json','confirmation-closed.json','frozen-test-closed.json']if(C/n).is_file()};a,k=_kernel();r['kernel_live']=live(a,k,r['owner.json']);print(json.dumps(r))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'Ns-six-residual-analysis-result','4',s4):'residuals',e.submit(remote,'win8-branch12-current-final','8',s8,py='C:/Python313/python.exe'):'Win8'}
 for f in concurrent.futures.as_completed(fs):
  k=fs[f];v=f.result()
  if k=='residuals':print([(r['source_job'],[(x['input_index'],x['candidate_lengths'],x['candidate_Ns'],x['within_timing'],x['jointly_within_original_tolerances'],len(x['measured_adjacent_count_sign_brackets']))for x in r['per_input']])for r in v['result']['cases']])
  else:print(json.dumps(v)[:2400])
