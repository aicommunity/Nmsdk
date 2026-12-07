from pathlib import Path
import json,sys,subprocess,shutil,ctypes as C
b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-count-two-sweep-win-g2';sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
c=b/'controls/windows-branch-count-two-sweeps-g2';o=b/'jobs/windows-branch-count-two-sweeps-g2';spec=json.loads((c/'specification.json').read_bytes())
r=dict(specification_file=file_record(c/'specification.json'),specification_keys=list(spec),specification={k:v for k,v in spec.items()if isinstance(v,(str,int,float,bool,type(None)))or k in ('original_job','job_file','source_initial_state')},native_owner=json.loads((o/'train/process/owned-process.json').read_bytes()),original_source_job=file_record(Path(spec['original_job']['path'])))
for p in (c/'dispatch.json',c/'state.json',c/'orchestration-terminal.json',c/'orchestration-exception.json'):
 if p.is_file():r[p.name]=json.loads(p.read_bytes())
old=b/'controls/windows-long-threshold-independent-audit-a2/dispatch.ps1'
r['dispatch_template']=old.read_text(encoding='utf-8-sig')
api=_Windows();memory=api.Memory();memory.length=C.sizeof(memory);api.check(api.memory_status(C.byref(memory)));r['available_physical_bytes']=int(memory.available_physical);r['disk_free_bytes']=shutil.disk_usage(b).free
print(json.dumps(r,allow_nan=False))
