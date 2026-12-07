from pathlib import Path
import json,subprocess,traceback
try:
 c=Path('C:/Projects/TimeLearnerWorker/controls/windows-prepared-long-model-threshold-a1');out=dict(files=[dict(path=p.relative_to(c).as_posix(),bytes=p.stat().st_size) for p in c.rglob('*') if p.is_file() and '.git' not in p.parts]);q=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',"$p=Get-CimInstance Win32_Process -Filter 'ProcessId=17188'; if($p){[pscustomobject]@{pid=$p.ProcessId;parent=$p.ParentProcessId;created=$p.CreationDate.ToString('o');executable=$p.ExecutablePath}|ConvertTo-Json -Compress}else{'null'}"],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=20);out['supervisor']=json.loads(q.stdout.decode('utf-8-sig'));out['process_query_rc']=q.returncode
 for n in ('prepare-supervisor.log','prepare-process/stderr.log'):
  p=c/n
  if p.exists():out[n]=p.read_text(errors='replace')[-8000:]
 print(json.dumps(out))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc())))
