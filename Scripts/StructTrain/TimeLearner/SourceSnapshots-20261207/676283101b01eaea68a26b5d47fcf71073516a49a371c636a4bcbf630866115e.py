from pathlib import Path
import ctypes as C,json,os,sys,datetime
b=Path('C:/Projects/TimeLearnerWorker');c=b/'controls/windows-two-sweep-primary-audit-ad4';source=b/'source-two-sweep-primary-audit-win-ad3';sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
api=_Windows();k=C.WinDLL('kernel32',use_last_error=True);k.OpenProcess.argtypes=[C.c_ulong,C.c_int,C.c_ulong];k.OpenProcess.restype=C.c_void_p
r=dict(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),job=c.name,restart_performed=False)
for leaf in ('queue-owner.json','queue-state.json','source-closure.json','process-result.json','terminal.json','exception.json'):
 p=c/leaf
 if p.is_file()and p.stat().st_size<256*1024:r[leaf]=json.loads(p.read_bytes())
o=b/'jobs/windows-branch-count-two-sweeps-g2'
for leaf in ('terminal.json','exception.json'):
 if(o/leaf).is_file():r['Train_'+leaf]=json.loads((o/leaf).read_bytes())
for label,p in (('queue',c/'queue-owner.json'),('audit',c/'process/owned-process.json'),('Train',o/'train/process/owned-process.json')):
 if p.is_file():
  saved=json.loads(p.read_bytes());handle=k.OpenProcess(0x101000,False,saved['pid'])
  if handle:
   try:
    identity=api.identity(handle);r[label+'_kernel']=dict(pid=saved['pid'],identity=identity,identity_matches=identity['creation_filetime']==saved['creation_filetime']and os.path.samefile(identity['executable'],saved['executable']),running=api.running(handle))
   finally:api.close(handle)
  else:r[label+'_kernel']=dict(pid=saved['pid'],open_error=C.get_last_error())
r['raw_trials']=len(list((o/'train/native').glob('raw-trial-*.json')))
import socket
r['worker_identity']=dict(hostname=socket.gethostname(),ipv4=sorted({a[4][0]for a in socket.getaddrinfo(socket.gethostname(),None,socket.AF_INET)}))
print(json.dumps(r,allow_nan=False))
