from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import sys,ctypes,json,hashlib
B=Path('D:/Projects/TimeLearnerWorker');j='classic-rs-capacitance-matched-cold-pair-win8-20261130-r4';C=B/'controls'/j;O=B/'jobs'/j;q=json.loads((C/'request.json').read_bytes());sys.path.insert(0,q['actor']);from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
api,k=_kernel();k.ProcessIdToSessionId.argtypes=[ctypes.c_ulong,ctypes.POINTER(ctypes.c_ulong)];k.ProcessIdToSessionId.restype=ctypes.c_int
out=dict(actor=q['actor'],actor_commit=q['actor_commit'],sdk=q['sdk'],actual_runtime=str(O/'native-runtime.json'),immutable_parent_json={p.name:dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())for p in O.glob('*.json')if p.name not in ['progress.json','terminal.json','failure.json']},Native_handles={})
sid=ctypes.c_ulong();api.check(k.ProcessIdToSessionId(k.GetCurrentProcessId(),ctypes.byref(sid)));out['SSH_session_id']=sid.value
for case in ['C-On','C-Off']:
 f=O/case/'train/process/owned-process.json'
 if f.is_file():
  owner=json.loads(f.read_bytes());handle=k.OpenProcess(0x101000,False,owner['pid']);record=dict(pid=owner['pid'])
  if handle:
   try:
    record.update(identity_matches=api.identity(handle)=={key:owner[key]for key in ['executable','creation_filetime']},signaled=api.wait(handle,0)==0);sid=ctypes.c_ulong();api.check(k.ProcessIdToSessionId(owner['pid'],ctypes.byref(sid)));record['Native_session_id']=sid.value
   finally:k.CloseHandle(handle)
  else:record['handle_absent']=True
  out['Native_handles'][case]=record
print(json.dumps(out))
'''
print(json.dumps(remote('Win8-C-On-immutable-archive-scope-and-real-Native-handles','8',s,py='C:/Python313/python.exe'))[:4000])
