from pathlib import Path
import hashlib,json,os,subprocess
base=Path('C:/Projects/TimeLearnerWorker')
prepared=json.loads((base/'git-transfers/terminal-physical-data8-win-a1/preparation.json').read_bytes())
assert prepared['prepared'] and not prepared['started'] and prepared['namespace_files']==5092
assert prepared['root']=='7047c695dbf33c9a2901e4209f9425ca727085e8' and prepared['pulse']=='0cf335ae08347f2d042d7eb3f5d05ef70a55789c'
assert prepared['controls_commit']=='d8922a5df0624034e086f54ff2473782508b35aa'
source=Path(prepared['source']);controls=Path(prepared['controls'])
env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0')
def git(repo,*args):return subprocess.check_output(['git','-C',str(repo),*args],env=env,stderr=subprocess.PIPE,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW)
assert git(controls,'rev-parse','HEAD').decode().strip()==prepared['controls_commit']
assert git(source,'rev-parse','HEAD').decode().strip()==prepared['root']
assert not git(source,'status','--porcelain','--untracked-files=all','--ignore-submodules=all').strip()
assert Path(prepared['launch_script']).read_bytes()==git(source,'show','HEAD:Scripts/StructTrain/TimeLearner/workers/windows-vs2026/launch-sdk-build.ps1')
attempt=prepared['attempt'];assert attempt=='windows-terminal-physical-data8-sdk-build-a1'
assert not (base/'requests'/attempt).exists() and not Path(prepared['build_specification']['output_root']).exists()
command=['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',prepared['launch_script'],
         '-ToolRoot',str(source),'-ToolCommit',prepared['root'],'-SpecificationBlob',prepared['specification_blob'],'-Attempt',attempt]
p=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
if p.returncode:raise RuntimeError('build_dispatch_failed:'+p.stderr.decode('utf-8',errors='replace')[-1500:])
receipt=json.loads(p.stdout.decode('utf-8-sig'));assert receipt['tool_commit']==prepared['root']
print(json.dumps(dict(dispatched=True,receipt=receipt,source=prepared['source'],root=prepared['root'],pulse=prepared['pulse'],controls_commit=prepared['controls_commit'],source_file_count=5092,scientific_worker_admitted=False,scientific_verdict=None)))
