from pathlib import Path
import sys,json,time,tarfile,hashlib,io,traceback
def publish_git_evidence(repo,parent,report,branch,out,files,message):
 import subprocess,os,hashlib,json
 subprocess.run(['git','-C',str(repo),'fetch','--no-recurse-submodules','https://github.com/aicommunity/Nmsdk.git',parent],check=True,capture_output=True)
 env=dict(os.environ,GIT_INDEX_FILE=str(out/'publish.index'))
 def git(*a,raw=None):return subprocess.check_output(['git','-C',str(repo),*a],input=raw,env=env).decode().strip()
 files['SHA256SUMS.json']=(json.dumps({k:hashlib.sha256(v).hexdigest() for k,v in files.items()},indent=2)+'\n').encode()
 git('read-tree',parent)
 for name,raw in files.items():git('update-index','--add','--cacheinfo','100644',git('hash-object','-w','--stdin',raw=raw),report+'/'+name)
 commit=git('commit-tree',git('write-tree'),'-p',parent,raw=(message+'\n').encode())
 git('update-ref','refs/heads/'+branch,commit,'0'*40)
 git('push','--recurse-submodules=no','git@github.com:aicommunity/Nmsdk.git','refs/heads/'+branch+':refs/heads/'+branch)
 assert git('ls-remote','git@github.com:aicommunity/Nmsdk.git','refs/heads/'+branch).split()[0]==commit
 print(json.dumps({'commit':commit,'report':report}),flush=True)
 return commit

base=Path("/home/user/timelearner-refactor");repo=base/"source-n1-measured-refinement-normal-a1"
out=Path(__file__).resolve().parent;trial=base/'readbacks/s04-native-wall-gate-normal-a1'
assert out==base/'readbacks/s04-native-wall-build-setup-publication-normal-a1'
def write(n,v):
 with (out/n).open('x') as f:json.dump(v,f,indent=2);f.write('\n')
try:
 stat=Path('/proc/3393105/stat');assert not stat.exists() or stat.read_text().rsplit(')',1)[1].split()[19]!="315730197"
 assert (trial/'exception.json').exists() and not (trial/'process').exists() and not (trial/'gtest.xml').exists()
 assert 'CancelNativeProbe' in (trial/'build.log').read_text()
 sys.path.insert(0,str(repo))
 from Scripts.StructTrain.TimeLearner.runtime import source_closure
 after=source_closure(repo);assert after==json.loads((trial/'source.json').read_text())
 write('post-failure-source.json',after)
 archive=out/'primary.tar.xz';records=[]
 with tarfile.open(archive,'w:xz',preset=6) as tar:
  sources=[(str(p.relative_to(trial)),p) for p in sorted(trial.rglob('*')) if p.is_file()]
  sources.append(('post-failure-source.json',out/'post-failure-source.json'))
  for name,p in sources:
   raw=p.read_bytes();info=tarfile.TarInfo(name);info.size=len(raw);info.mode=0o644;tar.addfile(info,io.BytesIO(raw));records.append({'path':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
 manifest={'kind':'native_wall_schedule_test_setup_failure','worker':'normal','numeric_root':'46a602a40b31f3e08983ee0e8bdb60006e69b73c','pulse':'151a3883137bf112519543f64aa0b9bbf500c579','reason':'new fixture called nonexistent public CancelNativeProbe; corrected using real Reset contract','native_tests_started':False,'declared_at_failed_attempt':64,'records':records,'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'scientific_verdict':None}
 files={'manifest.json':(json.dumps(manifest,indent=2)+'\n').encode(),'primary.tar.xz':archive.read_bytes(),'README.md':b'Native wall-policy first positive build stopped before tests: fixture used nonexistent public CancelNativeProbe. Core scheduling guard compiled; no model/runtime result inferred. Corrected fixture uses actual learner.Reset contract, preserves raw reset diagnostics, and expects Idle/no pending result. Complete failure retained before retry; source closure unchanged after build failure.\n'}
 commit=publish_git_evidence(repo,'46a602a40b31f3e08983ee0e8bdb60006e69b73c','Reports/StructTrain/TimeLearner/s04-native-wall-build-setup-normal-a1','codex/timelearner-native-wall-build-setup-normal-a1',out,files,'Preserve native wall-policy test fixture API compilation failure on normal')
 write('terminal.json',{'execution':'completed','commit':commit,'primary_members':len(records),'archive_bytes':archive.stat().st_size,'native_tests_started':False,'scientific_verdict':None})
except BaseException as error:
 write('exception.json',{'error':str(error),'traceback':traceback.format_exc()});raise
