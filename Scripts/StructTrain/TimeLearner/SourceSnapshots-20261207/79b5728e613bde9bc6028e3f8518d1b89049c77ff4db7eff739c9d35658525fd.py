from pathlib import Path
import json,subprocess,sys
b=Path('C:/Projects/TimeLearnerWorker');c=b/'controls/windows-offline-n4-branch-on-a1';out=b/'jobs/windows-offline-n4-branch-on-a1'
def git(*a):return subprocess.check_output(['git','-C',str(c),*a],stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
try:
 assert not out.exists() and not (c/'dispatch.json').exists()
 for n in ('worker.py','science-job.json','runtime.json','specification.json'):assert git('show','HEAD:'+n)==(c/n).read_bytes()
 script=(c/'dispatch.ps1').read_text(encoding='utf-8-sig')
 r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30)
 assert r.returncode==0,r.stderr.decode('cp866',errors='replace')[-1500:]
 task=json.loads(r.stdout.decode('utf-8-sig'));(c/'dispatch.json').write_text(json.dumps(task,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(dispatched=True,controls=str(c),controls_commit=git('rev-parse','HEAD').decode().strip(),task=task,specification=json.loads((c/'specification.json').read_bytes()),prior_File_dispatch_not_started=True,system_execution_policy_unchanged=True,scientific_verdict=None)))
except Exception as e:
 print(json.dumps(dict(dispatched=False,reason=str(e),traceback=__import__('traceback').format_exc())));raise SystemExit(1)
