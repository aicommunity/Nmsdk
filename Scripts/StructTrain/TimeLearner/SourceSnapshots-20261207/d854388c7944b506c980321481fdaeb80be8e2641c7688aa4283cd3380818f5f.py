from tl_remote_api_20261130 import *
import concurrent.futures
jobs={
 'audit12-current':('4',r'''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/M40-BranchNs-PSI10-closed-audit4-20261130');print(json.dumps({n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json','owner.json','progress.json']if(O/n).is_file()}))
'''),
 'm40-geometry2-start':('17',r'''from pathlib import Path
import json,sys
B=Path('/media/user/Data/TimeLearnerRefactor');O=B/'readbacks/stockgen-ns-branch-geometry2-m40-20261130';sys.path.insert(0,str(B/'operators/matrix-python-guard89-0a0d-20261129'));from Scripts.StructTrain.TimeLearner.contained_process import inspect
r={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json','preflight-accepted.json']if(O/n).is_file()};r['train']=inspect(O/'train/process/contained')if(O/'train/process/contained/request.json').is_file()else None;print(json.dumps(r))
'''),
 'win8-branchRs10-archive-current':('8',r'''from pathlib import Path
import json
O=Path('D:/Projects/TimeLearnerWorker/controls/branchrs-psi10-m40-win8-primary-20261130');print(json.dumps({n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json','owner.json']if(O/n).is_file()}))
''','C:/Python313/python.exe')}
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as e:
 fs={e.submit(remote,k,*v):k for k,v in jobs.items()}
 for f in concurrent.futures.as_completed(fs):print(fs[f],json.dumps(f.result())[:3500])
