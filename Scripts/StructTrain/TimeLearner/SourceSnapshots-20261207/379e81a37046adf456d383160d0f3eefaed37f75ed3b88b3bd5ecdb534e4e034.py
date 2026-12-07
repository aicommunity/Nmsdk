from pathlib import Path
import json,time,tarfile,hashlib,io,traceback,xml.etree.ElementTree as ET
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

base=Path('/home/user/timelearner-refactor')
out=Path(__file__).resolve().parent
assert out==base/'readbacks/s04-native-wall-baseline-publication-normal-a1'
trial=base/'readbacks/s04-native-wall-baseline-normal-a1'
def write(n,v):
 with (out/n).open('x') as f:json.dump(v,f,indent=2);f.write('\n')
try:
 deadline=time.monotonic()+15000
 while True:
  stat=Path('/proc/3363165/stat')
  if not stat.exists() or stat.read_text().rsplit(')',1)[1].split()[19]!='315486965':break
  assert time.monotonic()<deadline,'baseline_owner_still_running'
  time.sleep(5)
 terminal=json.loads((trial/'terminal.json').read_text()) if (trial/'terminal.json').exists() else None
 failure=json.loads((trial/'exception.json').read_text()) if (trial/'exception.json').exists() else None
 assert terminal is not None or failure is not None,'baseline_disappeared_without_terminal_or_exception'
 archive=out/'primary.tar.xz';records=[]
 with tarfile.open(archive,'w:xz',preset=6) as tar:
  for p in sorted(trial.rglob('*')):
   if not p.is_file():continue
   raw=p.read_bytes();name=str(p.relative_to(trial));info=tarfile.TarInfo(name);info.size=len(raw);info.mode=0o644;tar.addfile(info,io.BytesIO(raw));records.append({'path':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
 expected=bool(terminal and terminal['execution']=='expected_baseline_failure')
 gtest=ET.parse(trial/'gtest.xml').getroot().attrib if (trial/'gtest.xml').exists() else None
 manifest={'kind':'native_wall_schedule_baseline_attempt','source':'162afc02abc321368304c8913a12a8ab2195682b','pulse':'a18bf543007c52a3ac7a6fbb148a48cb2c351de3','rdk':'0a1c1d05a1b12de20feabf54a25712e210865791','expected_policy_rejection_missing_reproduced':expected,'declared_new_cases':32,'selected_baseline_cases':2,'gtest':gtest,'terminal':terminal,'setup_failure':failure,'records':records,'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'actual_wall_driven_skip_attested':False,'scientific_verdict':None}
 files={'manifest.json':(json.dumps(manifest,indent=2)+'\n').encode(),'primary.tar.xz':archive.read_bytes(),'README.md':b'Baseline attempt for explicit native unsupported wall-budget scheduling rejection. Two cases selected from32 declared cases: Classic N1 owner and Branch N1 generator, each MaxCalculationDuration=1000000000ms. Manifest distinguishes actual expected-policy failures from setup failures. No claim of actual wall-driven skipping, training convergence, classification, or full32-case acceptance. Rdk behavior/bool lifecycle contract unchanged.\n'}
 commit=publish_git_evidence(base/'source-n1-measured-refinement-normal-a1','162afc02abc321368304c8913a12a8ab2195682b','Reports/StructTrain/TimeLearner/s04-native-wall-baseline-normal-a1','codex/timelearner-native-wall-baseline-normal-a1',out,files,'Preserve native wall scheduling baseline attempt before owner guard changes')
 write('terminal.json',{'execution':'completed','commit':commit,'baseline_policy_gap_reproduced':expected,'primary_members':len(records),'archive_bytes':archive.stat().st_size,'scientific_verdict':None})
except BaseException as error:
 write('exception.json',{'error':str(error),'traceback':traceback.format_exc()});raise
