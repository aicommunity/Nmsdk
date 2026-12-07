from pathlib import Path
import json,sys,datetime
b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-two-sweep-recognition-worker-win-aq6';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
api,k=_kernel();op=b/'source-preparations/physical-threshold-DATA3-sdk43-win-dg21';out=b/'jobs/windows-physical-threshold-DATA3-sdk43-build-dg21';r={'observed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'preparation_task':task('TimeLearnerPrepare-physical-threshold-DATA3-sdk43-win-dg21'),'preparation':{},'build':{}}
for n in ['supervisor-owner.json','preparation-result.json','source-prepared.json','build-dispatch.json','terminal.json','exception.json']:
 p=op/n
 if p.is_file():
  d=json.loads(p.read_bytes())
  if n=='source-prepared.json':d={k:d[k]for k in ['prepared','root','pulse','expected_cpp_tests','namespace_files','controls_commit','attempt','source']if k in d}
  r['preparation'][n]=d
  if n=='supervisor-owner.json':r['preparation_owner_live']=live(api,k,d)
for n in ['terminal.json','exception.json','build-result.json','build-process/owned-process.json','build-process/result.json']:
 p=out/n
 if p.is_file():
  d=json.loads(p.read_bytes());r['build'][n]=d
  if n.endswith('owned-process.json'):r['build_owner_live']=live(api,k,d)
for folder,names in [(op,['supervisor-stdout.log','supervisor-stderr.log','preparation-process/stdout.log','preparation-process/stderr.log']),(out,['build-process/stdout.log','build-process/stderr.log'])]:
 for n in names:
  p=folder/n
  if p.is_file():
   size=p.stat().st_size
   with p.open('rb')as f:f.seek(max(0,size-3000));tail=f.read().decode(errors='replace')
   if 'preparation-process/stdout'not in n or not (op/'source-prepared.json').exists():r[str(p)]={'bytes':size,'tail':tail}
r['build_task']=task('TimeLearner-windows-physical-threshold-DATA3-sdk43-build-dg21')
r['build_directory_exists']=out.is_dir()
r['build_directory_files']=[str(x.relative_to(out))for x in out.rglob('*')if x.is_file()][:40]if out.is_dir()else[]
print(json.dumps(r))
