from pathlib import Path
import importlib.util,json,os,subprocess
base=Path('C:/Projects/TimeLearnerWorker');action='native'
path=base/'git-transfers/terminal-physical-data8-win-a1'/('prepared-'+action+'.json')
if not path.is_file():
 print(json.dumps(dict(dispatched=False,reason='stage_not_prepared',action=action)));raise SystemExit(0)
p=json.loads(path.read_bytes());assert p['prepared'] and p['action']==action
assert p['source_commit']=='7047c695dbf33c9a2901e4209f9425ca727085e8'
source=Path(p['source']);controls=Path(p['controls'])
env=dict(os.environ,GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0',PYTHONDONTWRITEBYTECODE='1')
def git(repo,*args):return subprocess.check_output(['git','-C',str(repo),*args],stderr=subprocess.PIPE,env=env,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW)
assert git(source,'rev-parse','HEAD').decode().strip()==p['source_commit']
assert git(controls,'rev-parse','HEAD').decode().strip()==p['controls_commit']
assert git(controls,'rev-parse','HEAD:specification.json').decode().strip()==p['specification_blob']
assert git(source,'cat-file','blob',p['specification_blob'])==(controls/'specification.json').read_bytes()
spec=json.loads((controls/'specification.json').read_bytes())
assert spec['source_commit']==p['source_commit']
assert p['worker_name']==('audit-closed-build.py' if action=='audit' else 'validate-native.py')
profile=source/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026'
for name in ('launch-sdk-build.ps1',p['worker_name']):
 assert (profile/name).read_bytes()==git(source,'show','HEAD:Scripts/StructTrain/TimeLearner/workers/windows-vs2026/'+name)
module=importlib.util.spec_from_file_location('closed_build_kernel_guard',profile/'audit-closed-build.py')
checks=importlib.util.module_from_spec(module);module.loader.exec_module(checks)
kernel=checks.verify_original_kernel(json.loads((base/'jobs/windows-terminal-physical-data8-sdk-build-a1/build-process/owned-process.json').read_bytes()))
assert not (base/'requests'/p['attempt']).exists() and not Path(spec['output_root']).exists()
command=['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',p['launch_script'],'-ToolRoot',str(source),'-ToolCommit',p['source_commit'],'-SpecificationBlob',p['specification_blob'],'-Attempt',p['attempt'],'-WorkerName',p['worker_name']]
result=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
if result.returncode:raise RuntimeError('stage_dispatch_failed:'+result.stderr.decode('utf-8',errors='replace')[-1500:])
receipt=json.loads(result.stdout.decode('utf-8-sig'))
assert receipt['tool_commit']==p['source_commit'] and receipt['specification_git_blob']==p['specification_blob']
print(json.dumps(dict(dispatched=True,action=action,receipt=receipt,kernel=kernel,controls_commit=p['controls_commit'],original_build_outcome_unchanged=True,scientific_verdict=None)))
