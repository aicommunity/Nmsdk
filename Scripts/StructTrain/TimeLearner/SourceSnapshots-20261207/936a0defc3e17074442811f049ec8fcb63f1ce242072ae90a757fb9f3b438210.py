from pathlib import Path
import ctypes as C,json,os,subprocess,sys,datetime,traceback
b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-two-sweep-primary-audit-win-ad3';c=b/'controls/windows-two-sweep-primary-audit-ad4'
sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.TimeLearner.runtime import file_record
api=_Windows();k=C.WinDLL('kernel32',use_last_error=True);k.OpenProcess.argtypes=[C.c_ulong,C.c_int,C.c_ulong];k.OpenProcess.restype=C.c_void_p
r=dict(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),job=c.name)
for leaf in ('queue-owner.json','queue-state.json','source-closure.json','process-result.json','terminal.json','exception.json','dispatch.json'):
 p=c/leaf
 if p.is_file()and p.stat().st_size<256*1024:r[leaf]=json.loads(p.read_bytes())
for label,p in (('queue',c/'queue-owner.json'),('audit',c/'process/owned-process.json'),('Train',b/'jobs/windows-branch-count-two-sweeps-g2/train/process/owned-process.json')):
 if p.is_file():
  saved=json.loads(p.read_bytes());handle=k.OpenProcess(0x101000,False,saved['pid'])
  if handle:
   try:
    identity=api.identity(handle);r[label+'_kernel']=dict(pid=saved['pid'],identity=identity,identity_matches=identity['creation_filetime']==saved['creation_filetime']and os.path.samefile(identity['executable'],saved['executable']),running=api.running(handle))
   finally:api.close(handle)
  else:r[label+'_kernel']=dict(pid=saved['pid'],open_error=C.get_last_error())
r['raw_trials']=len(list((b/'jobs/windows-branch-count-two-sweeps-g2/train/native').glob('raw-trial-*.json')))
try:
 from Scripts.StructTrain.TimeLearner.external_archive import _root,store
 assert r['queue_kernel']['identity_matches']and r['queue_kernel']['running']
 archive=_root('//10.245.1.12/Nmsdk-StructTrainExpArchive');catalog=archive/'experiments/2026-11-23/windows-two-sweep-count-primary-audit-ad4-controls.json'
 if not catalog.exists():
  bundle=c/'controls.bundle';assert not bundle.exists()
  subprocess.run(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(c),'bundle','create',str(bundle),'--all'],check=True,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30)
  commit=subprocess.check_output(['git','-C',str(c),'rev-parse','HEAD'],creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
  declaration=json.loads((c/'specification.json').read_bytes())
  record=dict(kind='timelearner_windows_two_sweep_primary_audit_controls',schema_version=1,source_root='3d23acecf1308207c9f715be561a13bc2678a619',controls_commit=commit,bundle=store(bundle,archive),original_job=declaration['original_job'],source_owner=declaration['source_owner'],expected_test_ids=declaration['expected_test_ids'],memory_bytes=declaration['memory_bytes'],maximum_wait_seconds=declaration['maximum_wait_seconds'],maximum_audit_seconds=declaration['maximum_audit_seconds'],current_Train_unchanged=True,full_primary_audit_not_yet_performed=True,scientific_verdict=None)
  catalog.write_text(json.dumps(record,indent=2)+'\n')
 r['controls_publication']=dict(catalog='/media/user/Data/Nmsdk-StructTrainExpArchive/'+catalog.relative_to(archive).as_posix(),record=json.loads(catalog.read_bytes()))
except BaseException as e:r['backup_error']=dict(reason=str(e),traceback=traceback.format_exc(),Task_not_restarted=True)
print(json.dumps(r,allow_nan=False))
