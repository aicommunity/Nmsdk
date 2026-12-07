from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,ctypes.wintypes as W,hashlib,json,os,sys,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-count-DATA-pipeline-win-a1'));sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.windows_process import _Windows
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 api=_Windows();k=C.WinDLL('kernel32',use_last_error=True);k.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];k.OpenProcess.restype=W.HANDLE
 def live(v):
  h=k.OpenProcess(0x101000,False,v['pid'])
  if not h:return dict(pid=v['pid'],running=False,open_error=C.get_last_error())
  try:
   ident=api.identity(h);match=ident['creation_filetime']==v['creation_filetime'] and os.path.samefile(ident['executable'],v['executable']);return dict(pid=v['pid'],matching_identity=match,running=match and api.running(h),identity=ident)
  finally:api.close(h)
 out=dict(observed_utc=datetime.now(timezone.utc).isoformat())
 for name in ('windows-count-stopped-threshold-a1','windows-count-physical-export-replay-queue-a1','windows-count-recognition-physical-export-a1','windows-count-recognition-physical-replay-a1'):
  c=b/'controls'/name;o=b/'jobs'/name;row={}
  for n in ('state.json','terminal.json','exception.json','orchestration-terminal.json','orchestration-exception.json','process-result.json','source-closure.json','prepare-export-result.json','prepare-replay-result.json'):
   p=c/n
   if p.exists() and p.stat().st_size<100000:row[n]=json.loads(p.read_bytes())
  p=c/'owner.json'
  if p.exists():row['supervisor_live']=live(json.loads(p.read_bytes()))
  for p in (c/'process/owned-process.json',o/'process/owned-process.json',c/'prepare-export-process/owned-process.json',c/'prepare-replay-process/owned-process.json',c/'independent-audit-process/owned-process.json'):
   if p.exists():row[str(p.relative_to(c)) if p.is_relative_to(c) else 'native_owner']=live(json.loads(p.read_bytes()))
  for n in ('terminal.json','exception.json','process-result.json'):
   p=o/n
   if p.exists() and p.stat().st_size<120000:row['output/'+n]=json.loads(p.read_bytes())
  p=c/'independent-audit.json'
  if p.exists():
   a=json.loads(p.read_bytes());row['audit_record']=file_record(p);row['audit_summary']={t:a.get(t) for t in ('complete_source_history_audited','source_model_revision')};ev=a.get('native_evidence',{});met=ev.get('metrics',{});row['native_audit']={t:ev.get(t) for t in ('frozen_model_verified',)};row['metrics_summary']={t:met.get(t) for t in ('validity','pooled_counts','effective_threshold')};row['trials']=[{t:r.get(t) for t in ('trial_id','sample_id','label','spike_count','target_hit','classification','maximum_potential')} for r in met.get('trials',[])]
  out[name]=row
 print(json.dumps(out,allow_nan=False))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc())))
