from tl_remote_api_20261130 import *
import concurrent.futures
s4=r'''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/M40-ClassicRecovery16-independent-Soma-LT-gallery4-20261130');print(json.dumps({n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json']if(O/n).is_file()}))
'''
s14=r'''from pathlib import Path
import json
B=Path('C:/Projects/TimeLearnerWorker');r={}
for j in ['classic-nsgen-cap32-win14-primary-20261130','branch-nsgen-cap32-win14-actual-test-20261130']:
 O=B/'controls'/j;r[j]={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json','controller-terminal.json','baseline-closed.json','confirmation-closed.json']if(O/n).is_file()}
print(json.dumps(r))
'''
s17=r'''from pathlib import Path
import json
B=Path('/media/user/Data/TimeLearnerRefactor');r={}
for j in ['Gen-Ns-fixed-rejected-geometry-burst-mechanism-M40-20261130','Gen-Ns-fixed-Branch-geometry-burst-mechanism-M40-20261130-r2']:
 O=B/'readbacks'/j;r[j]=dict(records={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json','branch-source-control-comparison.json']if(O/n).is_file()},completed={p.stem:json.loads(p.read_bytes())for p in O.glob('*-result.json')})
print(json.dumps(r))
'''
s12=r'''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/jump12-gen-ns-pair-test-20261130');print(json.dumps(dict(records={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json']if(O/n).is_file()},closed_phases=[p.name for p in O.glob('*-result.json')])))
'''
jobs={'Worker4-Recovery16-gallery':('4','python3',s4),'Win14-archive-and-Branch32':('14','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe',s14),'M40-Ns-response-results':('17','python3',s17),'Jump12-actual-pair-Test':('12','python3',s12)}
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as e:
 fs={e.submit(remote,'next-cycle-'+k,*[v[0],v[2]],py=v[1]):k for k,v in jobs.items()}
 for f in concurrent.futures.as_completed(fs):print(fs[f],json.dumps(f.result())[:3300])
