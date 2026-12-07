from pathlib import Path
import base64,hashlib,io,json,subprocess,sys,tarfile
b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-audited-response-timing-win-ar3';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import task
c=b/'controls/windows-audited-response-timing-validation-ar14';o=b/'jobs'/c.name
terminal=json.loads((c/'terminal.json').read_bytes());validation=json.loads((o/'validation/result.json').read_bytes());t=task('TimeLearner-'+c.name)
assert terminal['passed'] and validation['executed_tests']==11 and validation['assertion_status']=='passed' and not any(validation[k]for k in ('failures','errors','skipped'))
assert t['state']==3 and t['instances']==0 and t['last_result']==0 and terminal['process']['all_processes_closed']
def git(root,*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(root),*args],stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW,timeout=60)
bundles={}
for key,root in [('passed',c),('failed-before-tests',b/'controls/windows-audited-response-timing-validation-ar12')]:
 p=b/'git-transfers'/('20261123-report-rule-'+key+'-ar16.bundle');assert not p.exists();git(root,'bundle','create',str(p),'HEAD');git(root,'bundle','verify',str(p));raw=p.read_bytes();bundles[key]=dict(commit=git(root,'rev-parse','HEAD').decode().strip(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),base64=base64.b64encode(raw).decode())
members={}
for root,prefix in [(c,'passed-controls'),(o,'passed-results'),(b/'controls/windows-audited-response-timing-validation-ar12','failed-before-tests-controls')]:
 for p in root.rglob('*'):
  if not p.is_file()or '.git'in p.relative_to(root).parts:continue
  assert not p.is_symlink() and not p.is_junction();raw=p.read_bytes();assert len(raw)<8*1024**2
  members[prefix+'/'+p.relative_to(root).as_posix()]=raw
assert len(members)<100 and sum(map(len,members.values()))<8*1024**2
output=io.BytesIO()
with tarfile.open(fileobj=output,mode='w:xz')as tar:
 for name,raw in sorted(members.items()):
  info=tarfile.TarInfo(name);info.size=len(raw);info.mtime=0;tar.addfile(info,io.BytesIO(raw))
raw=output.getvalue()
# Retire only the exact idle task created by the failed dispatcher; no model
# or successful queue task is touched. Export its action/state before removal.
ps="$s=New-Object -ComObject Schedule.Service;$s.Connect();$f=$s.GetFolder([string][char]92);$t=$f.GetTask('TimeLearner-original-audit.json');if($t.State -ne 3 -or $t.GetInstances(0).Count -ne 0){throw 'task is live'};$a=$t.Definition.Actions.Item(1);if($a.Arguments -ne '/d /c \"C:\\Projects\\TimeLearnerWorker\\controls\\original-audit.json\\launch.cmd\"' -or $a.WorkingDirectory -ne 'C:\\Projects\\TimeLearnerWorker\\controls\\original-audit.json'){throw 'different task action'};$before=@{state=$t.State;last_result=$t.LastTaskResult;instances=0;arguments=$a.Arguments;working=$a.WorkingDirectory};$f.DeleteTask('TimeLearner-original-audit.json',0);@{removed_exact_idle_failed_task=$true;before=$before}|ConvertTo-Json -Depth 4 -Compress"
q=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=20)
retirement=dict(return_code=q.returncode)
if q.returncode==0:retirement['observation']=json.loads(q.stdout.decode('utf-8-sig'))
else:retirement['error']=q.stderr.decode(errors='replace')[:1000]
print(json.dumps(dict(kind='timelearner_report_input_validation_primary_export',schema_version=1,source_root='3edf1397a44ac2bed9c65191cd43ba39b93cdc24',passed=True,executed_tests=11,task=t,failed_task_retirement=retirement,controls_bundles=bundles,primary=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),members={n:dict(bytes=len(v),sha256=hashlib.sha256(v).hexdigest())for n,v in members.items()},base64=base64.b64encode(raw).decode()),native_models_executed=0,full_renderer_executed=False,new_full_model_reaudit_performed=False,scientific_verdict=None),allow_nan=False))
