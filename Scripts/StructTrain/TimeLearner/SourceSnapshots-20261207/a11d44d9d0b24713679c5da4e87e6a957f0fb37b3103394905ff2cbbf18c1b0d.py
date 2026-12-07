import pathlib,json,subprocess,os,hashlib,tarfile,io,traceback
base=pathlib.Path('/home/user/timelearner-refactor');repo=base/'source-legacy-completed-replay-normal-a1';out=base/'readbacks/s03-dataset-clock-reader-fixed-b3-a1';source=base/'source-dataset-clock-reader-fixed-b3-a1';out.mkdir(exist_ok=False);source.mkdir(exist_ok=False)
def write(n,v):(out/n).write_text(json.dumps(v,indent=2)+'\n')
def ticks(pid):return pathlib.Path('/proc',str(pid),'stat').read_text().rsplit(') ',1)[1].split()[19]
write('owned-supervisor.json',{'pid':os.getpid(),'start_ticks':ticks(os.getpid())})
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

try:
 root='068a488361910d21a04469aa97f32cf0cfbb695f';subprocess.run(['git','-C',str(repo),'fetch','--no-recurse-submodules','https://github.com/aicommunity/Nmsdk.git',root],check=True,capture_output=True)
 raw=subprocess.check_output(['git','-C',str(repo),'archive',root,'Scripts/StructTrain/TimeLearner'])
 with tarfile.open(fileobj=io.BytesIO(raw)) as t:
  assert all(not pathlib.PurePosixPath(m.name).is_absolute() and '..' not in pathlib.PurePosixPath(m.name).parts and not m.issym() and not m.islnk() for m in t.getmembers());t.extractall(source)
 artifacts=base/'readbacks/s03-dataset-clock-fixed-normal-b3/native-result'
 request={'reader_root':root,'source_archive_sha256':hashlib.sha256(raw).hexdigest(),'primary_commit':'b8306e23780a797c0fb832565e3be497723b6087','primary_path':str(artifacts),'tests':41,'arguments':['python3','-m','unittest','Scripts.StructTrain.TimeLearner.tests.test_capacitance_evidence','Scripts.StructTrain.TimeLearner.tests.test_learned_evidence','Scripts.StructTrain.TimeLearner.tests.test_dataset_clock_reports','Scripts.StructTrain.TimeLearner.tests.test_native_gate','-v']};write('request.json',request)
 env=dict(os.environ,TIMELEARNER_DATASET_CLOCK_ARTIFACTS=str(artifacts),TIMELEARNER_DATASET_CLOCK_EXTENDED='1',TIMELEARNER_NATIVE_GATE_DIR=str(artifacts),TIMELEARNER_CAPACITANCE_STATE_EVIDENCE_DIR=str(artifacts/'native'),TIMELEARNER_LEARNED_EVIDENCE_DIR=str(artifacts/'native'))
 with (out/'readers.log').open('xb') as log:
  p=subprocess.Popen(request['arguments'],cwd=source,env=env,stdout=log,stderr=subprocess.STDOUT);write('owned-readers.json',{'pid':p.pid,'start_ticks':ticks(p.pid)})
  try:rc=p.wait(timeout=1800)
  except subprocess.TimeoutExpired:
   p.terminate()
   try:p.wait(timeout=30)
   except subprocess.TimeoutExpired:p.kill();p.wait()
   rc='timeout'
 log=(out/'readers.log').read_text();passed=rc==0 and 'Ran 41 tests' in log and log.rstrip().endswith('OK') and 'skipped' not in log
 terminal={'execution':'completed','returncode':rc,'assertion_status':'passed' if passed else 'failed','expected':41,'scientific_verdict':None};write('terminal.json',terminal)
 files={p.name:p.read_bytes() for p in out.iterdir() if p.is_file()}
 bundle={'kind':'timelearner_dataset_clock_reader_evidence','schema_version':1,**terminal,'reader_root':root,'primary_commit':request['primary_commit'],'members':{n:hashlib.sha256(v).hexdigest() for n,v in files.items()},'scope':'Actual completed native34 gate: clock76 schema2 observations, completed/stopped C0 transfer, JUnit and corruption mutations; independent reader checks only, not full unit provenance acceptance.'};files['bundle.json']=(json.dumps(bundle,indent=2)+'\n').encode()
 commit=publish_git_evidence(repo,root,'Reports/StructTrain/TimeLearner/s03-dataset-clock-reader-fixed-b3-a1','codex/evidence-s03-dataset-clock-reader-fixed-b3-a1',out,files,'evidence: independent41 readers on fixed native34 primary and strict capture contracts');write('publication.json',{'commit':commit})
except BaseException as e:write('exception.json',{'reason':str(e),'traceback':traceback.format_exc()});raise
