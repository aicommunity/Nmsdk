from pathlib import Path
import os,sys,json,base64,hashlib
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import sys,json,base64,subprocess
B=Path('/home/user/timelearner-refactor');sys.path.insert(0,str(B/'operators/geometry-audit-production-55405cc0632a-20261202'))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
O=B/'readbacks/Elder-ClassicNs-geometry8-full-audit-DATA-20261202-r3';t=json.loads((O/'terminal.json').read_bytes());audit=O/'full-primary-audit.json'
assert t['execution']=='completed'and file_record(audit)==t['full_primary_audit']
S=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner/Elder-ClassicNs-quarter-geometry8-only-20261202/geometry8-train');state=inspect(S/'process/contained');assert state['all_processes_closed']
owner=json.loads((O/'owner.json').read_bytes());p=Path('/proc')/str(owner['pid']);assert not p.exists()or(p/'stat').read_text().rsplit(') ',1)[1].split()[19]!=owner['start_ticks']
print(json.dumps(dict(terminal=file_record(O/'terminal.json'),audit=file_record(audit),terminal_bytes=base64.b64encode((O/'terminal.json').read_bytes()).decode(),audit_bytes=base64.b64encode(audit.read_bytes()).decode(),native_source_closure_observed_on='Elder',native_source_closure=state,audit_owner=file_record(O/'owner.json'),audit_controller_closed=True)))
'''
r=remote('geometry8-recognition-source-20261202','11',s,timeout=45)
(T/'tl-geometry8-recognition-source-20261202.json').write_text(json.dumps(r,indent=2)+'\n','utf8')
print(json.dumps(dict(terminal=r['terminal'],audit=r['audit'],native_source_closed=r['native_source_closure']['all_processes_closed'],audit_controller_closed=r['audit_controller_closed'])))
