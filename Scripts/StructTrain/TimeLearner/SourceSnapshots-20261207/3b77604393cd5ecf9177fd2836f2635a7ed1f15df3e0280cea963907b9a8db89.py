from tl_remote_api_20261130 import *
import concurrent.futures
s8=r'''from pathlib import Path
import json,sys
B=Path('D:/Projects/TimeLearnerWorker');A=B/'source-large-observation-calibration-20261130';sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.runtime import file_record
C=B/'controls/branch-nsgen-geometry2-win8-actual-test-20261130';audit=B/'jobs/M40-geometry2-Branch-and-roundrobin-Classic-full-audit-Win8-20261130';row=audit/'stockgen-ns-classic-roundrobin1-m40-20261130-result.json';print(json.dumps(dict(study={n:json.loads((C/n).read_bytes())for n in ['controller-terminal.json','failure.json']if(C/n).exists()},request=json.loads((C/'request.json').read_bytes()),next_row=file_record(row),next_result=json.loads(row.read_bytes()))))
'''
s17=r'''from pathlib import Path
import json,sys
B=Path('/media/user/Data/TimeLearnerRefactor');N=B/'readbacks/stockgen-ns-classic-m40-20261130/train/native';g=json.loads((N/'composite-measurements/group-000012.json').read_bytes())['candidate_binding']['model_identity']['model'];f=json.loads((B/'readbacks/Gen-Ns-fixed-rejected-geometry-burst-mechanism-M40-20261130/classic-Ns1/native/initial-state.json').read_bytes())['identity']['model'];r={}
for k in ['nodes','bindings','caches']:
 a=g[k];b=f[k];r[k]=dict(a_first=a[0],b_first=b[0],a_last=a[-4:],b_last=b[-7:])
print(json.dumps(dict(identity=r,requests=[p.name for p in (B/'requests').iterdir()if p.is_dir()and any(x in p.name.lower()for x in ['trim','tau','fast','asym','gen','nextseg','post'])])))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'dispatch-inspect-'+name,ip,s,py=py):name for name,ip,py,s in [('Win8','8','C:/Python313/python.exe',s8),('M40','17','python3',s17)]}
 for f in concurrent.futures.as_completed(fs):print(fs[f],json.dumps(f.result())[:15000])
