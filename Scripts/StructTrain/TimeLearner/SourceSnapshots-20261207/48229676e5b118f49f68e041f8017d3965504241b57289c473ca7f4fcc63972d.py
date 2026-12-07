from pathlib import Path
import json,os,subprocess
b=Path('C:/Projects/TimeLearnerWorker')
prepared=json.loads((b/'git-transfers/measured-count-native-win-a2/prepared-native.json').read_bytes())
source=Path(prepared['source']);c=Path(prepared['controls']);name=prepared['attempt']
assert prepared['prepared'] and not prepared['started'] and prepared['source_commit']=='17ea413eeca88c695d70d4fa900caa1b988abbb4'
assert name=='windows-measured-count-native114-a2' and prepared['worker_name']=='validate-native.py'
assert prepared['original_build_accepted'] is False and prepared['original_execution']=='descendants_remaining'
assert not (b/'requests'/name).exists() and not (b/'jobs'/name).exists()
env=dict(os.environ,GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0')
def git(repo,*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(repo),*args],env=env,stderr=subprocess.PIPE,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
assert git(c,'rev-parse','HEAD')==prepared['controls_commit'] and git(c,'rev-parse','HEAD:specification.json')==prepared['specification_blob']
assert git(source,'rev-parse','HEAD')==prepared['source_commit']
command=['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',prepared['launch_script'],
 '-ToolRoot',str(source),'-ToolCommit',prepared['source_commit'],'-SpecificationBlob',prepared['specification_blob'],
 '-Attempt',name,'-WorkerName','validate-native.py']
p=subprocess.run(command,capture_output=True,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW)
if p.returncode:raise RuntimeError('existing_native_launcher_failed:'+p.stderr.decode('utf-8',errors='replace')[-1000:])
print(json.dumps(dict(dispatched=True,controls=str(c),controls_commit=prepared['controls_commit'],receipt=json.loads(p.stdout.decode('utf-8-sig')),
 expected_cpp_tests=114,original_build_accepted=False,original_execution='descendants_remaining',scientific_worker_admitted=False,scientific_verdict=None)))
