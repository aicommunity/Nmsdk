from tl_remote_api_20261130 import *
import concurrent.futures
s8=r'''from pathlib import Path
import json
B=Path('D:/Projects/TimeLearnerWorker');C=B/'controls/classic-nsgen-robustness-win8-analysis-primary-20261130';r={}
for n in ['terminal.json','failure.json']:
 if(C/n).exists():
  x=json.loads((C/n).read_bytes());r[n]={k:v for k,v in x.items()if k!='receipt'}
O=B/'jobs'/C.name
if(O/'matrix-result.json').is_file():
 q=json.loads((O/'matrix-result.json').read_bytes());r['matrix-result']=dict(matrix=q['matrix'],new_foils_counts=q['new_foils']['counts'],paired_same_cadence_first_trials=len(q['paired_same_cadence_first_trials']),all16_first_trials_preserved=q['all16_first_trials_preserved'])
print(json.dumps(r))
'''
s17=r'''from pathlib import Path
import json
O=Path('/media/user/Data/TimeLearnerRefactor/readbacks/M40-closed-ClassicNs-geometry2-to-Data2-20261130-r2');r={}
for n in ['waiting.json','plan.json','terminal.json','failure.json']:
 if(O/n).exists():r[n]=json.loads((O/n).read_bytes())
print(json.dumps(r))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'Win8-33-analysis-current','8',s8,py='C:/Python313/python.exe'):'8',e.submit(remote,'Data2-offload-r2-current','17',s17):'17'}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:5000])
  except BaseException as ex:print(fs[f],str(ex))
