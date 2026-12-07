from pathlib import Path
import json,os,subprocess
b=Path('C:/Projects/TimeLearnerWorker');c=b/'controls/measured-count-closed-build-audit-win-a1'
prepared=json.loads((c/'prepared.json').read_bytes());source=Path(prepared['source'])
assert prepared['prepared'] and not prepared['started'] and prepared['source_commit']=='17ea413eeca88c695d70d4fa900caa1b988abbb4'
name=prepared['attempt'];assert name=='windows-measured-count-native-closed-build-audit-a1'
assert not (b/'requests'/name).exists() and not (b/'jobs'/name).exists()
env=dict(os.environ,GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0')
def git(repo,*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(repo),*args],
 env=env,stderr=subprocess.PIPE,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
assert git(c,'rev-parse','HEAD')==prepared['controls_commit'] and git(c,'rev-parse','HEAD:specification.json')==prepared['specification_blob']
assert git(source,'rev-parse','HEAD')==prepared['source_commit']
# Use the same process-scoped invocation as the existing SDK launchers. The
# machine/user policy is not changed; only this owned launcher process runs it.
command=['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',
 str(source/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026/launch-sdk-build.ps1'),
 '-ToolRoot',str(source),'-ToolCommit',prepared['source_commit'],'-SpecificationBlob',prepared['specification_blob'],
 '-Attempt',name,'-WorkerName','audit-closed-build.py']
p=subprocess.run(command,capture_output=True,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW)
if p.returncode:raise RuntimeError('existing_audit_launcher_failed:'+p.stderr.decode('utf-8',errors='replace')[-1000:])
receipt=json.loads(p.stdout.decode('utf-8-sig'))
print(json.dumps(dict(dispatched=True,controls=str(c),controls_commit=prepared['controls_commit'],receipt=receipt,
 original_build_accepted=False,original_execution='descendants_remaining',original_returncode=0,
 native114_started=False,scientific_worker_admitted=False,scientific_verdict=None)))
