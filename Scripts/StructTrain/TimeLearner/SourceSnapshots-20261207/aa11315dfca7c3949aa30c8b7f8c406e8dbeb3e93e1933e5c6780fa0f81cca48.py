from pathlib import Path
import hashlib,json,os,subprocess
base=Path('C:/Projects/TimeLearnerWorker')
prepared=json.loads((base/'git-transfers/measured-count-native-win-a1/preparation.json').read_bytes())
assert prepared['prepared'] and not prepared['started'] and prepared['namespace_files']==5136
assert prepared['root']=='39561ed24a085bf4c4c5c10c641a1e98e1f0efcd' and prepared['pulse']=='b03e13857cd7656a8ff1ff3162d28b25e90bb5a4'
assert prepared['controls_commit']=='5d34c32f3ce3f846806bc8a5829c9ded82cb9c75'
assert prepared['expected_cpp_tests']==114 and prepared['rdk']=='561986e9f336ee5914e2d119de90b005e06f3639'
source=Path(prepared['source']);controls=Path(prepared['controls'])
env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0')
def git(repo,*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(repo),*args],env=env,stderr=subprocess.PIPE,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW)
assert git(controls,'rev-parse','HEAD').decode().strip()==prepared['controls_commit']
assert git(source,'rev-parse','HEAD').decode().strip()==prepared['root']
assert not git(source,'status','--porcelain','--untracked-files=all','--ignore-submodules=all').strip()
assert Path(prepared['launch_script']).read_bytes()==git(source,'show','HEAD:Scripts/StructTrain/TimeLearner/workers/windows-vs2026/launch-sdk-build.ps1')
prior=base/'jobs/windows-count-recognition-physical-replay-a1'
prior_result=json.loads((prior/'process-result.json').read_bytes());assert prior_result['execution']=='completed' and prior_result['all_processes_closed']
assert json.loads((prior/'terminal.json').read_bytes())['all_eight_waveforms_and_events_preserved']
import ctypes as C,sys
sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
api=_Windows();memory=api.Memory();memory.length=C.sizeof(memory);api.check(api.memory_status(C.byref(memory)));assert memory.available_physical>6*1024**3

attempt=prepared['attempt'];assert attempt=='windows-measured-count-native-sdk-build-a1'
assert not (base/'requests'/attempt).exists() and not Path(prepared['build_specification']['output_root']).exists()
command=['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',prepared['launch_script'],
         '-ToolRoot',str(source),'-ToolCommit',prepared['root'],'-SpecificationBlob',prepared['specification_blob'],'-Attempt',attempt]
p=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
if p.returncode:raise RuntimeError('build_dispatch_failed:'+p.stderr.decode('utf-8',errors='replace')[-1500:])
receipt=json.loads(p.stdout.decode('utf-8-sig'));assert receipt['tool_commit']==prepared['root']
print(json.dumps(dict(dispatched=True,receipt=receipt,source=prepared['source'],root=prepared['root'],pulse=prepared['pulse'],controls_commit=prepared['controls_commit'],source_file_count=5136,scientific_worker_admitted=False,scientific_verdict=None)))
