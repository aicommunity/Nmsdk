from pathlib import Path
import hashlib,json,os,subprocess
b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-physical-repeat-win-ea7';bundle=b/'downloads/physical-repeat-source-ea6.bundle';head='75110fa16336416f15adf7f2ea2cd8b17051b521'
assert bundle.is_file()and not actor.exists();env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GIT_OPTIONAL_LOCKS='0')
def git(*args,cwd=b):
 p=subprocess.run(['git','-c','maintenance.auto=false','-c','gc.auto=0',*args],cwd=cwd,env=env,stdin=subprocess.DEVNULL,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=180)
 if p.returncode:raise RuntimeError('Git operation failed: '+p.stderr.decode(errors='replace')[-1200:])
 return p.stdout.decode().strip()
git('clone','--shared','--no-checkout',str(b/'source-candidate-cap-tools-win-dp6'),str(actor));git('config','gc.auto','0',cwd=actor);git('config','maintenance.auto','false',cwd=actor)
git('fetch','--no-recurse-submodules',str(bundle),'HEAD',cwd=actor)
git('sparse-checkout','init','--no-cone',cwd=actor);(actor/'.git/info/sparse-checkout').write_text('/Scripts/\n/.gitattributes\n');git('checkout','--detach',head,cwd=actor)
assert git('rev-parse','HEAD',cwd=actor)==head and not git('status','--porcelain','--untracked-files=all','--ignore-submodules=all',cwd=actor)
names=['prepared_physical_repeat.py','prepared_physical_study.py','windows_stopped_recognition_study.py','tests/test_actual_physical_repeat_preparation.py'];records={}
for name in names:
 p=actor/'Scripts/StructTrain/TimeLearner'/name;records[name]=dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
print(json.dumps(dict(actor=str(actor),head=head,bundle=dict(bytes=bundle.stat().st_size,sha256=hashlib.sha256(bundle.read_bytes()).hexdigest()),files=records,SDK_or_active_source_not_modified=True,tests_not_yet_run=True,scientific_verdict=None)))
