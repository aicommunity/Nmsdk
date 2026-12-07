from pathlib import Path
import hashlib,json,os,subprocess
base=Path('C:/Projects/TimeLearnerWorker')
prepared=json.loads((base/'git-transfers/terminal-physical-data8-win-a5/preparation.json').read_bytes())
assert prepared['prepared'] and not prepared['started'] and prepared['namespace_files']==5100
assert prepared['root']=='bd9ea23aedd3520c2695fc6cb1d083921053f888' and prepared['pulse']=='1c8d0112061cb9025ef9205b0d8d735d62fcbe39'
assert prepared['controls_commit']=='e3b104c3642d2638f25baf5db6ddc95b9edb0865'
assert prepared['expected_cpp_tests']==108 and prepared['rdk']=='561986e9f336ee5914e2d119de90b005e06f3639'
source=Path(prepared['source']);controls=Path(prepared['controls'])
env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0')
def git(repo,*args):return subprocess.check_output(['git','-C',str(repo),*args],env=env,stderr=subprocess.PIPE,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW)
assert git(controls,'rev-parse','HEAD').decode().strip()==prepared['controls_commit']
assert git(source,'rev-parse','HEAD').decode().strip()==prepared['root']
assert not git(source,'status','--porcelain','--untracked-files=all','--ignore-submodules=all').strip()
assert Path(prepared['launch_script']).read_bytes()==git(source,'show','HEAD:Scripts/StructTrain/TimeLearner/workers/windows-vs2026/launch-sdk-build.ps1')
prior=base/'jobs/windows-terminal-physical-data8-native86-a4'
if not (prior/'terminal.json').is_file() or not (prior/'native-gate/process/result.json').is_file():
    print(json.dumps(dict(dispatched=False,reason='original_A3_native81_not_terminal')));raise SystemExit(0)
prior_result=json.loads((prior/'native-gate/process/result.json').read_bytes())
assert prior_result['all_processes_closed'] is True
import importlib.util
module=importlib.util.spec_from_file_location('prior_native_kernel_guard',base/'source-terminal-physical-data8-win-a4/Scripts/StructTrain/TimeLearner/workers/windows-vs2026/audit-closed-build.py')
checks=importlib.util.module_from_spec(module);module.loader.exec_module(checks)
checks.verify_original_kernel(json.loads((prior/'native-gate/process/owned-process.json').read_bytes()))

attempt=prepared['attempt'];assert attempt=='windows-terminal-physical-data8-sdk-build-a5'
assert not (base/'requests'/attempt).exists() and not Path(prepared['build_specification']['output_root']).exists()
command=['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',prepared['launch_script'],
         '-ToolRoot',str(source),'-ToolCommit',prepared['root'],'-SpecificationBlob',prepared['specification_blob'],'-Attempt',attempt]
p=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
if p.returncode:raise RuntimeError('build_dispatch_failed:'+p.stderr.decode('utf-8',errors='replace')[-1500:])
receipt=json.loads(p.stdout.decode('utf-8-sig'));assert receipt['tool_commit']==prepared['root']
print(json.dumps(dict(dispatched=True,receipt=receipt,source=prepared['source'],root=prepared['root'],pulse=prepared['pulse'],controls_commit=prepared['controls_commit'],source_file_count=5100,scientific_worker_admitted=False,scientific_verdict=None)))
