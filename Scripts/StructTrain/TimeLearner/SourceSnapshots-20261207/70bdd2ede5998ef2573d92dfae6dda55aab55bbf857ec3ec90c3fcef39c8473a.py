from pathlib import Path
import json,time,hashlib,tarfile,io,traceback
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

base=Path("/home/user/timelearner-refactor")
out=Path(__file__).resolve().parent
assert out==base/'readbacks/s01-inherited-publication-normal-a1'
reader=base/'readbacks/s01-inherited-reader-normal-a2'
native=base/'readbacks/s01-inherited-native-normal-a4'
def write(n,v):
 with (out/n).open('x') as f:json.dump(v,f,indent=2);f.write('\n')
try:
 deadline=time.monotonic()+45000
 while not (reader/'terminal.json').exists():
  if (reader/'exception.json').exists():raise RuntimeError('reader_failed:'+str(reader/'exception.json'))
  stat=Path('/proc/3339783/stat')
  assert stat.exists() and stat.read_text().rsplit(')',1)[1].split()[19]=="315299660",'reader_owner_gone_without_terminal'
  assert time.monotonic()<deadline,'publication_wait_budget_exhausted'
  time.sleep(5)
 result=json.loads((reader/'terminal.json').read_text())
 assert result['reader_tests']==7 and result['tests']==16 and result['trials']==56 and result['known_trial_soma_pairs']==72
 for p in [reader,native]:
  owned=json.loads((p/'pid.json').read_text())
  while True:
   stat=Path('/proc')/str(owned['pid'])/'stat'
   if not stat.exists() or stat.read_text().rsplit(')',1)[1].split()[19]!=owned['start_ticks']:break
   assert time.monotonic()<deadline
   time.sleep(1)
 archive=out/'primary.tar.xz';records=[]
 with tarfile.open(archive,'w:xz',preset=6) as tar:
  sources=[('native-run/'+str(p.relative_to(native)),p) for p in sorted(native.rglob('*')) if p.is_file()]
  sources += [('reader/'+n,reader/n) for n in ['job.py','pid.json','terminal.json','reader-tests.log','inventory.json','primary-files.json','git-fetch.log','git-materialize.log']]
  for name,p in sources:
   raw=p.read_bytes();item=tarfile.TarInfo(name);item.size=len(raw);item.mode=0o644;tar.addfile(item,io.BytesIO(raw))
   records.append({'path':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
 manifest={'kind':'inherited_native_gate','worker':'normal','numeric_root':'ff2eb1129c4d3d57e767058ab7e512236168c794','reader_root':'5b6dd147200a37ea93f303cbb01408312555e5ac','rdk':'b34223ef113ca60a817589995205de06af77543a','math_tests':6,'native_tests':16,'reader_tests':7,'declared_probe_packets':56,'complete_positive_probes':48,'expected_unprepared_rejections':8,'known_trial_soma_pairs':72,'records':records,'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'visual_acceptance_complete':False,'scientific_verdict':None}
 files={'manifest.json':(json.dumps(manifest,indent=2)+'\n').encode(),'primary.tar.xz':archive.read_bytes(),'README.md':b'Closed inherited native gate: Math6, native16, reader7. Classic/Branch N0/N1 2000/20000Hz Activity/reset and local-frequency rejection.56 explicit packets;48 positive probes/72 soma pairs;8 intentionally unprepared multirate rejections retain unknown context. Initial configured graph, not actual trained continuation or full lifecycle/profile matrix. Full native corpus, exact JUnit and loader provenance preserved. Temporal rendering/visual acceptance pending; no scientific classification verdict.\n'}
 commit=publish_git_evidence(base/'source-n1-measured-refinement-normal-a1','ff2eb1129c4d3d57e767058ab7e512236168c794','Reports/StructTrain/TimeLearner/s01-inherited-native-gate-normal-a1','codex/timelearner-inherited-native-gate-normal-a1',out,files,'Record closed inherited-property native and reader gate on normal')
 write('terminal.json',{'execution':'completed','commit':commit,'archive_bytes':archive.stat().st_size,'primary_members':len(records),'scientific_verdict':None})
except BaseException as error:
 write('exception.json',{'error':str(error),'traceback':traceback.format_exc()});raise
