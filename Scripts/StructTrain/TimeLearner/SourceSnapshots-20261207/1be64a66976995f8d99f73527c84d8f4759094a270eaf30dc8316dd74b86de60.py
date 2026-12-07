from tl_remote_api_20261130 import *
import concurrent.futures
s4=r'''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/M40-BranchNs-PSI10-closed-audit4-20261130');print(json.dumps({n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json','progress.json']if(O/n).is_file()}))
'''
s8=r'''from pathlib import Path
import json
O=Path('D:/Projects/TimeLearnerWorker/controls/branchrs-psi10-m40-win8-primary-20261130');print(json.dumps({n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json']if(O/n).is_file()}))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'audit12-final-readback','4',s4):'Worker4',e.submit(remote,'branchRs10-archive-final-readback','8',s8,py='C:/Python313/python.exe'):'Win8'}
 for f in concurrent.futures.as_completed(fs):print(fs[f],json.dumps(f.result())[:3000])
