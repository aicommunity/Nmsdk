from pathlib import Path
import sys,json,time,tarfile,hashlib,io,traceback,xml.etree.ElementTree as ET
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
out=Path(__file__).resolve().parent;trial=base/'readbacks/s04-native-wall-gate-normal-a2'
def write(n,v):
 with (out/n).open('x') as f:json.dump(v,f,indent=2);f.write('\n')
try:
 stat=Path('/proc/3403212/stat');assert not stat.exists() or stat.read_text().rsplit(')',1)[1].split()[19]!="315812646"
 tree=ET.parse(trial/'gtest.xml').getroot()
 assert tree.attrib['tests']=='66' and tree.attrib['failures']=='4' and tree.attrib['errors']=='0'
 failed=[c for c in tree.findall('.//testcase') if c.find('failure') is not None]
 assert {c.get('name') for c in failed}=={'ClassicN0OwnerLarge','ClassicN1OwnerLarge','BranchN0OwnerLarge','BranchN1OwnerLarge'}
 assert all('restored.observation->valid' in c.find('failure').get('message','') for c in failed)
 sys.path.insert(0,str(repo))
 from Scripts.StructTrain.TimeLearner.runtime import source_closure
 after=source_closure(repo);assert after==json.loads((trial/'source.json').read_text())
 write('post-failure-source.json',after)
 summaries=[]
 for p in sorted((trial/'native').rglob('*owner_1000000000_probe_4.json')):
  j=json.loads(p.read_text());assert j['status']=='completed' and j['complete'] and not j['valid']
  assert j['reasons']==['peak_ambiguous:input0'];summaries.append({'path':str(p.relative_to(trial)),'result':j})
 assert len(summaries)==4
 archive=out/'primary.tar.xz';records=[]
 with tarfile.open(archive,'w:xz',preset=6) as tar:
  sources=[(str(p.relative_to(trial)),p) for p in sorted(trial.rglob('*')) if p.is_file()]
  sources.append(('post-failure-source.json',out/'post-failure-source.json'))
  for name,p in sources:
   raw=p.read_bytes();info=tarfile.TarInfo(name);info.size=len(raw);info.mode=0o644;tar.addfile(info,io.BytesIO(raw));records.append({'path':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
 manifest={'kind':'native_wall_schedule_positive_control_assertion_failure','worker':'normal','numeric_root':'efdf7a3afa5b1c0167fc78fff957c0cdc70d7782','pulse':'151a3883137bf112519543f64aa0b9bbf500c579','native_tests':66,'passed':62,'failed':4,'reason':'whole-burst positive controls requested isolated-window peak selection; actual observation complete with ambiguous peaks','summaries':summaries,'records':records,'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'scientific_verdict':None}
 files={'manifest.json':(json.dumps(manifest,indent=2)+'\n').encode(),'primary.tar.xz':archive.read_bytes(),'README.md':b'66 actual native wall-policy cases: 62 passed, four restored positive controls failed validity because the whole-burst isolated window contained multiple peaks. Complete observations and raw waveforms preserved. Corrected test selects AssignedBurstWave with explicit pulse0 assertion; no algorithm, physics, tolerances or validity rules relaxed. This is an execution-policy gate, not scientific classification.\n'}
 commit=publish_git_evidence(repo,'efdf7a3afa5b1c0167fc78fff957c0cdc70d7782','Reports/StructTrain/TimeLearner/s04-native-wall-assertion-normal-a2','codex/timelearner-native-wall-assertion-normal-a2',out,files,'Preserve actual native wall-policy positive-control ambiguity on normal')
 write('terminal.json',{'execution':'completed','commit':commit,'primary_members':len(records),'archive_bytes':archive.stat().st_size,'scientific_verdict':None})
except BaseException as error:
 write('exception.json',{'error':str(error),'traceback':traceback.format_exc()});raise
