from tl_remote_api_20261130 import *
import concurrent.futures
s14=r'''from pathlib import Path
import json,sys
B=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(B/'source-generated-catalogue-20261130'));from Scripts.StructTrain.TimeLearner.runtime import file_record
r={}
for j in ['branch-nsgen-cap32-win14-actual-test-20261130','classic-gen-ns32-pulse-dependence14-20261130']:
 C=B/'controls'/j;r[j]={n:json.loads((C/n).read_bytes())for n in ['controller-terminal.json','terminal.json','failure.json','repeat-result.json','third-pulse-prepared.json']if(C/n).exists()}
p=B/'jobs/Win14-NsGen-cap8-cap32-four-full-Train-audits-20261130-r2/Classic-cap8-result.json';r['next_source']=dict(record=file_record(p),row=json.loads(p.read_bytes()),previous_request=json.loads((B/'controls/classic-nsgen-cap32-win14-actual-test-20261130/request.json').read_bytes()));print(json.dumps(r))
'''
s17=r'''from pathlib import Path
import json
B=Path('/media/user/Data/TimeLearnerRefactor');O=B/'readbacks/Gen-Ns-fixed-rejected-geometry-upper-counts-M40-20261130-r2';r={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json']if(O/n).exists()};r['completed']=[p.name for p in O.glob('*-result.json')];print(json.dumps(r))
'''
s12=r'''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/Jump12-GenNs-pair-original-Train-and-actual-Test-primary-20261130');print(json.dumps({n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json']if(O/n).exists()}))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as e:
 fs={e.submit(remote,'late-status-'+ip,ip,s,py=py):ip for ip,py,s in [('14','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe',s14),('17','python3',s17),('12','python3',s12)]}
 for f in concurrent.futures.as_completed(fs):print(fs[f],json.dumps(f.result())[:9000])
