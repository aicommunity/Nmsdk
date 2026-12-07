from pathlib import Path
import json,subprocess,sys
b=Path('C:/Projects/TimeLearnerWorker');old=b/'controls/windows-offline-n4-branch-on-a1';failed=b/'jobs/windows-offline-n4-branch-on-a1';name='windows-offline-n4-branch-on-a2';c=b/'controls'/name;out=b/'jobs'/name
try:
 assert json.loads((failed/'exception.json').read_bytes())['reason']=='invalid_windows_process_budget' and not list(failed.rglob('owned-process.json'))
 assert not c.exists() and not out.exists();c.mkdir();spec=json.loads((old/'specification.json').read_bytes());sys.path.insert(0,spec['source']);sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
 def write(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
 for p in old.glob('*.json'):
  if p.name!='dispatch.json':(c/p.name).write_bytes(p.read_bytes())
 worker=(old/'worker.py').read_text();assert worker.count('maximum_processes=128')==1;worker=worker.replace('maximum_processes=128','maximum_processes=64');(c/'worker.py').write_text(worker,encoding='utf-8',newline='\n')
 job=json.loads((c/'science-job.json').read_bytes());job['configuration']['run_id']='offline-science/20261120/windows/branch/N4/N1/a2';job.pop('sha256');job['sha256']=digest(job);write(c/'science-job.json',job);spec.update(output=str(out),controls=str(c),job_id=name,science_job_sha256=job['sha256'],native_maximum_processes=64,prior_attempt_failed_before_native_launch=True);write(c/'specification.json',spec);(c/'.gitattributes').write_text('* -text\n')
 def git(*a):return subprocess.check_output(['git','-C',str(c),*a],stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
 git('init','-q');git('config','user.name','TimeLearner Agent');git('config','user.email','timelearner@local');git('config','core.autocrlf','false');git('add','-f','.');git('commit','-qm','Match supported64 Windows child process budget before offline science')
 script=(old/'dispatch.ps1').read_text(encoding='utf-8-sig').replace('windows-offline-n4-branch-on-a1',name);(c/'dispatch.ps1').write_text(script,encoding='utf-8-sig');r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30);assert r.returncode==0,r.stderr.decode('cp866',errors='replace')[-1000:];task=json.loads(r.stdout.decode('utf-8-sig'));write(c/'dispatch.json',task)
 print(json.dumps(dict(dispatched=True,controls=str(c),controls_commit=git('rev-parse','HEAD'),task=task,specification=spec,prior_failure_preserved=True,scientific_verdict=None)))
except Exception as e:
 print(json.dumps(dict(dispatched=False,reason=str(e),traceback=__import__('traceback').format_exc())));raise SystemExit(1)
