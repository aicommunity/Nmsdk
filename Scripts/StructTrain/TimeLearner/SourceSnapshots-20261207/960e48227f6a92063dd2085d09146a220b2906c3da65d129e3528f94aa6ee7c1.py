import pathlib,json,hashlib,io,tarfile,gzip,subprocess,time,os,sys,traceback
b=pathlib.Path('/home/user/timelearner-refactor');repo=b/'source-legacy-completed-replay-normal-a1';run=b/'readbacks/s07-capacitance-owner-current-normal-c2';out=b/'readbacks/s07-capacitance-owner-publication-current-normal-c2';out.mkdir(exist_ok=False)
def write(n,d):(out/n).write_text(json.dumps(d,indent=2)+'\n')
write('owned-publisher.json',{'pid':os.getpid(),'start_ticks':pathlib.Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19]})
try:
 owner=json.loads((run/'owned-supervisor.json').read_text());deadline=time.monotonic()+43200
 while True:
  p=pathlib.Path('/proc',str(owner['pid']),'stat')
  if not p.exists() or p.read_text().rsplit(') ',1)[1].split()[19]!=owner['start_ticks']:break
  if time.monotonic()>deadline:raise RuntimeError('owner_still_live_no_publication')
  time.sleep(2)
 statuses={}
 for label,count in [('native',8)]:
  p=run/(label+'-result/result.json')
  if p.exists():
   v=json.loads(p.read_text());inventory=v['inventory']
   if inventory is not None:assert inventory['observed']==count
   else:assert v['validity']!='valid' and v['assertion_status']=='not_assessed'
   statuses[label]={'inventory':inventory,'execution':v['execution'],'validity':v['validity'],'assertion_status':v['assertion_status'],'reason':v.get('reason')}
 mappings={}
 for label in ['native']:
  mapping_path=run/(label+'-result/process/loaded-files.json')
  if mapping_path.exists():mappings[label]=[row for row in json.loads(mapping_path.read_text()) if pathlib.Path(row['path']).name.startswith('libasan.so')]
 mapped=bool(mappings.get('native'))
 files={'actual-libasan-mappings.json':(json.dumps(mappings,indent=2)+'\n').encode()}
 for p in sorted(run.rglob('*')):
  assert not p.is_symlink()
  if p.is_file():files['gate/'+p.relative_to(run).as_posix()]=p.read_bytes()
 assert files
 buf=io.BytesIO()
 with gzip.GzipFile(fileobj=buf,mode='wb',mtime=0) as gz:
  with tarfile.open(fileobj=gz,mode='w') as t:
   for n,raw in files.items():i=tarfile.TarInfo(n);i.size=len(raw);t.addfile(i,io.BytesIO(raw))
 archive=buf.getvalue();bundle={'kind':'timelearner_capacitance_ownership_evidence','schema_version':1,'root':'3a1b7fe1f0a2a958d034736613f2793abe16c5ec','pulselib':'f899ef024698afa7bc8e9a17f2307116368048da','rdk':'a62393f7791cc4ad10d1c2c11f255b3db3334f89','statuses':statuses,'unexpected_libasan_mappings':mapped,'acceptance_status':('passed' if not mapped and (run/'terminal.json').exists() and json.loads((run/'terminal.json').read_text()).get('returncodes')=={'native':0,'readers':0} else 'incomplete_or_failed'),'archive_sha256':hashlib.sha256(archive).hexdigest(),'archive_bytes':len(archive),'members':{n:hashlib.sha256(raw).hexdigest() for n,raw in files.items()},'scope':'Native C0 ownership8 frame schema2: exact original C0/scales and actual L/Ns/Rs continuity across Reset, growth and shrink/regrowth. Full physical graphs retain their own real identities; legal released/unowned bank graph changes are reported separately.48 native snapshots plus19 JUnit/independent reader controls on success. No automatic C-trim search, full mode matrix or scientific verdict.','scientific_verdict':None}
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
 
 commit=publish_git_evidence(repo,'3a1b7fe1f0a2a958d034736613f2793abe16c5ec','Reports/StructTrain/TimeLearner/s07-capacitance-owner-current-normal-c2','codex/evidence-s07-capacitance-owner-current-normal-c2',out,{'primary.tar.gz':archive,'bundle.json':(json.dumps(bundle,indent=2)+'\n').encode()},'evidence: native original capacitance ownership baseline8')
 write('publication.json',{'commit':commit,'bundle':bundle})
except BaseException as e:write('exception.json',{'reason':str(e),'traceback':traceback.format_exc()});raise
