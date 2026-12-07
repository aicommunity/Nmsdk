from pathlib import Path
import base64,ctypes as C,datetime,hashlib,io,json,os,shutil,subprocess,sys,tarfile

b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-two-sweep-recognition-worker-win-aq6';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
from Scripts.StructTrain.TimeLearner.runtime import file_record
api,k=_kernel();c=b/'controls/windows-two-sweep-recognition-aq7';o=b/'jobs'/c.name;u=b/'controls/windows-doubled-source-admission-aq3';uo=b/'jobs'/u.name
r=dict(kind='timelearner_windows_doubled_recognition_live_and_controls_export',schema_version=1,
 observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),job=c.name,task=task('TimeLearner-'+c.name),
 unit_task=task('TimeLearner-'+u.name),disk_free_bytes=shutil.disk_usage(b).free)
for leaf in ('queue-owner.json','queue-state.json'):
 p=c/leaf
 if p.is_file():r[leaf]=json.loads(p.read_bytes())
for leaf in ('terminal.json','exception.json'):
 p=o/leaf
 if p.is_file():r[leaf]=json.loads(p.read_bytes())
assert 'exception.json'not in r and r['task']['state']==4 and r['task']['instances']==1
assert r['unit_task']['state']==3 and r['unit_task']['instances']==0 and r['unit_task']['last_result']==0
assert r['queue-state.json']['source_native_running'] and r['queue-state.json']['source_primary_running'] and live(api,k,r['queue-owner.json'])
r['queue_kernel_live']=True
native=json.loads((b/'jobs/windows-branch-count-two-sweeps-g2/train/process/owned-process.json').read_bytes());r['current_native']=dict(owner=native,kernel_live=live(api,k,native));assert r['current_native']['kernel_live']
r['raw_trials']=sum(1 for _ in (b/'jobs/windows-branch-count-two-sweeps-g2/train/native').glob('raw-trial-*.json'))
r['phases_started']=[p.name for p in o.iterdir()if p.is_dir()]
assert not r['phases_started']
def git(place,*args):
 q=subprocess.run(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(place),*args],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=60,check=True);return q.stdout
bundles={}
for label,place in [('recognition',c),('admission',u)]:
 target=b/'git-transfers'/('20261123-'+label+'-controls-aq9.bundle');assert not target.exists();git(place,'bundle','create',str(target),'HEAD');git(place,'bundle','verify',str(target));raw=target.read_bytes();assert len(raw)<1024**2
 bundles[label]=dict(commit=git(place,'rev-parse','HEAD').decode().strip(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),base64=base64.b64encode(raw).decode())
members={}
def add(root,p,prefix):
 assert p.is_file() and not p.is_symlink() and not p.is_junction();raw=p.read_bytes();assert len(raw)<8*1024**2
 name=prefix+'/'+p.relative_to(root).as_posix();members[name]=dict(raw=raw,sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw))
for root,prefix in [(u,'admission-controls'),(uo,'admission-results'),(b/'fixtures/count-two-sweep-source-admission-aq3','admission-fixture')]:
 for p in root.rglob('*'):
  if p.is_file() and '.git'not in p.relative_to(root).parts:add(root,p,prefix)
assert len(members)<150 and sum(x['bytes']for x in members.values())<16*1024**2
archive=io.BytesIO()
with tarfile.open(fileobj=archive,mode='w:xz')as tar:
 for name,item in sorted(members.items()):
  info=tarfile.TarInfo(name);info.size=item['bytes'];info.mtime=0;tar.addfile(info,io.BytesIO(item['raw']))
raw=archive.getvalue();r['Git_controls_bundles']=bundles;r['admission_primary_archive']=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),members={n:{k:v[k]for k in ('bytes','sha256')}for n,v in members.items()},base64=base64.b64encode(raw).decode())
print(json.dumps(r,allow_nan=False))
