from pathlib import Path
import os,sys,json,hashlib,subprocess,io,tarfile,shutil,datetime
B=Path('/home/user/timelearner-refactor');J='s02-composite-archive-a1-static-retirement';O=B/'readbacks'/J;C=Path(str(O)+'-container');T=B/'source-composite-archive-root-elder-a1';PARENT='9b9a38f1a5d8842ada5e167d9bdbf33bd24b6381';ROOT='d433acf6ed250e7ed5da781970b3963a51c56a26';OLDREPO=B/'evidence-composite-archive-elder-normal-a1';STAGE=B/'publication-composite-archive-a1-static-retirement';RUNTIME=B/'runtime-s07-composite-archive-elder-normal-a1'
sys.dont_write_bytecode=True;sys.path.insert(0,str(T));os.environ['GIT_OPTIONAL_LOCKS']='0'
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.runtime import source_closure
load=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();rec=lambda p:{'bytes':p.stat().st_size,'sha256':sha(p)}
def inv(p):return {v.relative_to(p).as_posix():rec(v) for v in p.rglob('*') if v.is_file()}
def git(p,*a,data=None):return subprocess.check_output(['git','-C',str(p),*a],input=data)
r=Reservations.open_existing(B/'resource-reservations.sqlite3')
def fresh():
 c=inspect(C);rows=[v for v in r.inspect()['leases'] if v['job_id']==J];assert c['all_processes_closed'] and c['state']['LoadState']=='not-found' and len(rows)==1 and rows[0]['state']=='released';return {'closure':c,'lease':rows[0]}
f=fresh();assert load(O/'terminal.json')['static_AR_retirement_passed'];assert not (O/'exception.json').exists();STAGE.mkdir(exist_ok=False)
def write(n,v):p=STAGE/n;p.write_text(json.dumps(v,indent=2)+'\n');return p
originalO=inv(O);originalC=inv(C);plan=load(O/'approved-exact-retirement-plan.json');assert len(plan)==7 and len({v['path'] for v in plan})==7 and all(not Path(v['path']).exists() for v in plan)
before=load(O/'runtime-historical-before.json');after=load(O/'runtime-after-retirement.json');assert inv(RUNTIME)==after=={k:v for k,v in before.items() if k not in {q['relative'] for q in plan}}
for row in plan:assert before[row['relative']]=={'bytes':row['identity']['bytes'],'sha256':row['sha256']} and row['identity']['links']==1 and row['historical_artifact_commit']==PARENT
journal=[json.loads(v) for v in (O/'unlink-journal.jsonl').read_text().splitlines()];assert len(journal)==14
for row,prep,done in zip(plan,journal[::2],journal[1::2]):assert prep['event']=='unlink_prepared' and all(prep[k]==v for k,v in row.items()) and done['event']=='unlinked' and done['path']==row['path'] and done['inode']==row['identity']['inode'] and done['sha256']==row['sha256']
for phase in ['initial']+[str(i) for i in range(7)]:
 p=load(O/('process-guard-'+phase+'.json'));assert not p['matched_A1_runtime'] and not p['unrecognized_unreadable_current_uid_contexts'];a=load(O/('A1-closure-'+phase+'.json'));assert a['state']=='ready' and a['reservation_state']=='released'
protected=load(O/'protected-before.json');assert protected==load(O/'protected-after.json') and len(protected)==3
for path,files in protected.items():assert inv(Path(path))==files
assert load(O/'resources-before.json')==load(O/'resources-after.json')==inv(B/'source-composite-archive-bin-elder-a1')
cache=load(O/'source-cache-before.json');assert cache==load(O/'source-cache-after.json') and cache['source']==source_closure(B/'source-integrated-acceptance-normal-a1') and cache['CMakeCache']==rec(B/'build-integrated-acceptance-normal-a1/CMakeCache.txt')
meta=load(O/'registry-metadata-before-after.json');assert meta['before']==meta['after'] and meta['unchanged']
raw=git(OLDREPO,'show',PARENT+':Reports/StructTrain/TimeLearner/s07-composite-archive-elder-normal-a1/primary.tar.xz');assert hashlib.sha256(raw).hexdigest()=='f0c51e899db7a6ad91e138235bd2997b0387d12ac677d55aa844d4056e9e01ff'
with tarfile.open(fileobj=io.BytesIO(raw),mode='r:xz') as archive:assert json.load(archive.extractfile('s07-composite-archive-elder-normal-a1/observer/runtime-current-postclosure.json'))==before
result=load(O/'result.json');facts={'kind':'closed_published_failed_A1_exact7_AR_retirement','schema_version':1,'historical_artifact_commit':PARENT,'historical_runtime_manifest_preserved_as_past':True,'post_retirement_runtime_equals_historical':False,'retired_files':plan,'journal_entries':14,'logical_bytes':result['logical_bytes'],'allocated_bytes':result['allocated_bytes'],'free_before':result['free_before'],'free_after_worker':result['free_after'],'free_at_observer':shutil.disk_usage(B).free,'actual_reclaimed_available_at_worker':result['free_after']-result['free_before'],'all_remaining_A1_ELF_INI_files_unchanged':True,'protected_three_other_runtimes_resources_source_common_build_unchanged':True,'kernel_closed':True,'lease_released':True,'producer_asserted_regular_single_link_AR_magic_and_immediate_identity_checks':True,'new_cpp_model_numerical_execution':False,'scientific_verdict':None,'whole_plan_complete':False,'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
write('verification.json',facts);write('current-runtime-postclosure.json',inv(RUNTIME));write('fresh-closed-maintenance.json',f);(STAGE/'publisher-source.py').write_bytes(Path(__file__).read_bytes())
files={}
for label,p in [('worker',O),('controller',C),('observer',STAGE)]:
 for q in p.rglob('*'):
  if q.is_file():files[J+'/'+label+'/'+q.relative_to(p).as_posix()]=q
for name in ['worker','supervisor']:
 p=Path('/tmp/timelearner-composite-archive-a1-static-retirement-'+name+'.py');files[J+'/original-producers/'+p.name]=p
assert (O/'producer.py').read_bytes()==Path('/tmp/timelearner-composite-archive-a1-static-retirement-worker.py').read_bytes();files[J+'/supervisor.log']=B/'readbacks/launch-composite-archive-a1-static-retirement.log'
assert inv(O)==originalO and inv(C)==originalC;bundle=create_native_bundle(files,STAGE/'packed',dictionary_bytes=32*1024**2);assert inv(O)==originalO and inv(C)==originalC
publication=write('publication-verification.json',{'facts':facts,'original_outputs_unchanged':True,'fresh_after_archive':fresh(),'archive_members':len(files)})
repo=B/'evidence-composite-archive-a1-static-retirement';assert not repo.exists();subprocess.run(['git','init','--quiet',str(repo)],check=True)
for pack in (T/'.git/objects/pack').glob('*.pack'):
 with pack.open('rb') as stream:subprocess.run(['git','-C',str(repo),'index-pack','--stdin','--promisor'],stdin=stream,stdout=subprocess.PIPE,check=True)
parentDelta=git(OLDREPO,'pack-objects','--stdout','--revs',data=(PARENT+'\n^'+ROOT+'\n').encode());subprocess.run(['git','-C',str(repo),'index-pack','--stdin','--promisor'],input=parentDelta,stdout=subprocess.PIPE,check=True);(repo/'.git/shallow').write_text(PARENT+'\n')
def rg(*a,data=None):return git(repo,*a,data=data).decode().strip()
prefix='Reports/StructTrain/TimeLearner/'+J;payloads={prefix+'/primary.tar.xz':(STAGE/'packed/primary.tar.xz').read_bytes(),prefix+'/bundle.json':(STAGE/'packed/bundle.json').read_bytes(),prefix+'/verification.json':(STAGE/'verification.json').read_bytes(),prefix+'/publication-verification.json':publication.read_bytes()}
def tree(previous,changes):
 entries={}
 if previous:
  for raw in git(repo,'ls-tree','-z',previous).split(b'\0'):
   if raw:
    h,n=raw.split(b'\t',1);m,k,s=h.decode().split();entries[n.decode()]=(m,k,s)
 groups={}
 for n,v in changes.items():
  a,sep,tail=n.partition('/')
  if sep:groups.setdefault(a,{})[tail]=v
  else:entries[a]=('100644','blob',rg('hash-object','-w','--stdin',data=v))
 for n,v in groups.items():entries[n]=('040000','tree',tree(entries[n][2] if n in entries else None,v))
 return rg('mktree','-z','--missing',data=b''.join((m+' '+k+' '+s+'\t'+n).encode()+b'\0' for n,(m,k,s) in sorted(entries.items())))
commit=rg('-c','user.name=Codex','-c','user.email=codex@openai.com','commit-tree',tree(rg('rev-parse',PARENT+'^{tree}'),payloads),'-p',PARENT,data=b'Retire exactly7 closed published A1 derived AR caches with historical manifest retained\n');rg('update-ref','refs/heads/evidence',commit);pack=STAGE/'evidence.pack'
with pack.open('xb') as stream:subprocess.run(['git','-C',str(repo),'pack-objects','--stdout','--revs'],input=(commit+'\n^'+PARENT+'\n').encode(),stdout=stream,check=True)
answer={'evidence_commit':commit,'parent':PARENT,'prefix':prefix,'archive_members':len(files),'archive_bytes':bundle['archive_bytes'],'archive_sha256':bundle['archive_sha256'],'pack_path':str(pack),'pack':rec(pack),'kind':facts['kind'],'retired_files':7,'free_after_worker':result['free_after']};write('publication-result.json',answer);print(json.dumps(answer),flush=True)