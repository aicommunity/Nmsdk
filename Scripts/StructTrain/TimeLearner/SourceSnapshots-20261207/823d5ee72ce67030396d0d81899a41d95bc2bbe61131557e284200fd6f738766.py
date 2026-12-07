from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
B=Path('D:/Projects/TimeLearnerWorker');C=B/'controls/classic-nsgen-robustness-win8-analysis-primary-20261130-r2';O=B/'jobs'/C.name;r={}
for n in ['terminal.json','failure.json']:
 if(C/n).exists():
  q=json.loads((C/n).read_bytes());r[n]={k:v for k,v in q.items()if k!='receipt'}
if(O/'matrix-result.json').exists():
 q=json.loads((O/'matrix-result.json').read_bytes());r['matrix_result']=dict(matrix=q['matrix'],new_foils_counts=q['new_foils']['counts'],all16_first_trials_preserved=q['all16_first_trials_preserved'])
r['output_files']=[p.name for p in O.iterdir()]if O.exists()else[];print(json.dumps(r))
'''
print(json.dumps(remote('Win8-closed-33-r2-analysis-current','8',s,py='C:/Python313/python.exe'))[:12000])
