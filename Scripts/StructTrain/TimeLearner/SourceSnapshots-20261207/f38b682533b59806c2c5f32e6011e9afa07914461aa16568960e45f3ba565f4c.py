from tl_remote_api_20261130 import *
import concurrent.futures
s4=r'''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/Gen-Ns-one-to32-independent-analysis4-20261130');r={}
for n in ['terminal.json','failure.json']:
 if(O/n).exists():
  x=json.loads((O/n).read_bytes());r[n]={k:v for k,v in x.items()if k!='receipt'}
print(json.dumps(r))
'''
s8=r'''from pathlib import Path
import json
B=Path('D:/Projects/TimeLearnerWorker');r={}
for j in ['classic-nsgen-robustness-win8-20261130','classic-nsgen-robustness-win8-analysis-primary-20261130']:
 C=B/'controls'/j;x={}
 for n in ['terminal.json','failure.json','progress.json']:
  if(C/n).exists():
   v=json.loads((C/n).read_bytes());x[n]={k:z for k,z in v.items()if k not in('stages','repeat','receipt')}
 O=B/'jobs'/j
 if(O/'matrix-result.json').exists():
  v=json.loads((O/'matrix-result.json').read_bytes());x['matrix-result']=dict(matrix=v['matrix'],new_foils_counts=v['new_foils']['counts'],all16_first_trials_preserved=v['all16_first_trials_preserved'])
 r[j]=x
print(json.dumps(r))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'Ns-one-to32-analysis4-first-status','4',s4):'4',e.submit(remote,'Win8-closed-33-matrix-and-pair-status','8',s8,py='C:/Python313/python.exe'):'8'}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:8500])
  except BaseException as ex:print(fs[f],str(ex))
