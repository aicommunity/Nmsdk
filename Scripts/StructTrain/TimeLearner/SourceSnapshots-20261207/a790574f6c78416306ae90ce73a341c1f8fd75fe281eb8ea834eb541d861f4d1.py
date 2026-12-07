from pathlib import Path
import json,sys,ctypes as C,datetime
b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-two-sweep-recognition-win-aq2';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.TimeLearner.runtime import file_record
api=_Windows();k=C.WinDLL('kernel32',use_last_error=True);k.OpenProcess.argtypes=[C.c_ulong,C.c_int,C.c_ulong];k.OpenProcess.restype=C.c_void_p;k.CloseHandle.argtypes=[C.c_void_p]
def observed(saved):
 h=k.OpenProcess(0x101000,False,saved['pid'])
 if not h:return dict(pid=saved['pid'],kernel_handle_missing=True)
 try:
  v=api.identity(h);return dict(pid=saved['pid'],identity=v,identity_matches=v['creation_filetime']==saved['creation_filetime'],running=api.running(h))
 finally:k.CloseHandle(h)
c=b/'controls/windows-doubled-source-admission-aq3';o=b/'jobs/windows-doubled-source-admission-aq3';r=dict(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),job=c.name)
for leaf in ('terminal.json','exception.json','process-result.json'):
 p=c/leaf
 if p.is_file():r[leaf]=json.loads(p.read_bytes())
p=o/'validation/result.json'
if p.is_file():r['validation']=json.loads(p.read_bytes())
p=c/'process/owned-process.json'
if p.is_file():r['unit_process']=observed(json.loads(p.read_bytes()))
p=b/'jobs/windows-branch-count-two-sweeps-g2/train/process/owned-process.json';r['current_native']=observed(json.loads(p.read_bytes()));r['raw_trials']=sum(1 for _ in (b/'jobs/windows-branch-count-two-sweeps-g2/train/native').glob('raw-trial-*.json'))
templates=[]
for control in (b/'controls').iterdir():
 p=control/'specification.json'
 if not p.is_file()or p.stat().st_size>128*1024:continue
 s=json.loads(p.read_bytes())
 if s.get('kind')!='timelearner_prepared_diagnostic':continue
 e=Path(s['inputs'])/'native-job-source.json'
 if not e.is_file()or e.stat().st_size>128*1024:continue
 x=json.loads(e.read_bytes());trials=x.get('job',{}).get('trials',[])
 if len(trials)==8:templates.append(dict(control=str(control),envelope=file_record(e),target=[t.get('pattern_isi')for t in trials if t.get('label')=='target'],kind=x.get('kind')))
r['candidate_templates']=templates
print(json.dumps(r,allow_nan=False))
