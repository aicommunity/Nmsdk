from pathlib import Path
import hashlib,json,os,subprocess
b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-physical-repeat-win-ea9';head='75110fa16336416f15adf7f2ea2cd8b17051b521';pack=b/'downloads/physical-repeat-source-ea8.pack';manifest=json.loads((b/'downloads/physical-repeat-source-ea8.json').read_bytes());assert manifest['commit']==head and hashlib.sha256(pack.read_bytes()).hexdigest()==manifest['pack']['sha256']=='8c213fbd00a1b303c99c12330f9916a5bd2af04eb9c79e9db7afba07ab2e3322'and not actor.exists()
env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0')
def git(*args,cwd=b,stdin=None):
 p=subprocess.run(['git','-c','maintenance.auto=false','-c','gc.auto=0',*args],cwd=cwd,env=env,stdin=stdin or subprocess.DEVNULL,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=180)
 if p.returncode:raise RuntimeError(p.stderr.decode(errors='replace')[-1400:])
 return p.stdout.decode().strip()
git('init','-q',str(actor));git('config','core.autocrlf','false',cwd=actor);git('config','core.sparseCheckout','true',cwd=actor);git('config','gc.auto','0',cwd=actor);git('config','maintenance.auto','false',cwd=actor)
with pack.open('rb')as stream:imported=git('index-pack','--stdin',cwd=actor,stdin=stream)
(actor/'.git/shallow').write_text(head+'\n');(actor/'.git/info/sparse-checkout').write_text('/Scripts/\n/.gitattributes\n');git('checkout','--detach',head,cwd=actor)
assert git('rev-parse','HEAD',cwd=actor)==head and not git('status','--porcelain','--untracked-files=all','--ignore-submodules=all',cwd=actor)
count=0
for name,row in manifest['inventory'].items():
 if name.startswith('Scripts/'):
  p=actor/name;assert p.stat().st_size==row['bytes']and hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'];count+=1
assert count==manifest['selected_files']==968
print(json.dumps(dict(actor=str(actor),head=head,actual_materialized_Scripts_verified=count,all_selected_source_bytes_equal_original_Git=True,source_pack=manifest['pack'],shallow_code_projection_not_full_SDK=True,failed_initial_thin_bundle_actor_preserved=str(b/'source-physical-repeat-win-ea7'),active_SDK_and_sources_unchanged=True,tests_not_yet_run=True,scientific_verdict=None)))
