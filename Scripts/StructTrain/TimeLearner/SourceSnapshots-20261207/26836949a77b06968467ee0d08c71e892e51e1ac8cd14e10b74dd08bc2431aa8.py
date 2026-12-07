from pathlib import Path
import ctypes,json,os,sys,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-stopped-count-baseline-win-a1'));sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.windows_process import _Windows
 p=b/'jobs/windows-branch-count-m4-a3/train/native/job.json';job=json.loads(p.read_bytes());search=job['configuration']['search']
 out=dict(search_configuration=search,model_initial=dict((k,job['configuration']['model'][k]) for k in ('frequency_hz','initial_isi','normalization','branch')))
 c=b/'controls/windows-count-stopped-baseline-a1'
 for n in ('state.json','orchestration-terminal.json','orchestration-exception.json','audit-result.json'):
  if (c/n).exists():out[n]=json.loads((c/n).read_bytes())
 p=c/'audit-process/owned-process.json'
 if p.exists():
  v=json.loads(p.read_bytes());api=_Windows();k=ctypes.WinDLL('kernel32',use_last_error=True);k.OpenProcess.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong];k.OpenProcess.restype=ctypes.c_void_p;k.CloseHandle.argtypes=[ctypes.c_void_p];h=k.OpenProcess(0x101000,False,v['pid'])
  if h:
   try:
    a=api.identity(h);out['audit_owner']=dict(pid=v['pid'],same_creation=a['creation_filetime']==v['creation_filetime'],same_executable=os.path.samefile(a['executable'],v['executable']),running=api.running(h))
   finally:k.CloseHandle(h)
  else:out['audit_owner']=dict(pid=v['pid'],open_error=ctypes.get_last_error())
 if (c/'independent-audit.json').exists():
  a=json.loads((c/'independent-audit.json').read_bytes());out['audit_small']={k:a.get(k) for k in ('kind','reason','protocol','complete_source_history_audited','all_input_bytes_unchanged','report_family_response_requirement_met')}
  if 'native_evidence' in a:out['audit_counts']=a['native_evidence']['metrics']['pooled_counts']
 print(json.dumps(out))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc())))
