from pathlib import Path
import subprocess,tarfile,io,json,sys,os,traceback,hashlib
base=Path("/home/user/timelearner-refactor");out=Path(__file__).resolve().parent
assert out.parent==(base/'readbacks').resolve() and out.name=='s02-source-reference-normal-a1'
assert {p.name for p in out.iterdir()} <= {'job.py','pid.json','supervisor.log'}
repo=base/'source-n1-measured-refinement-normal-a1';code='eaf6c5fbba055264a51987e3437bfbc14b02d0f2';revision='422647a2dff24d5783f95f2a2980507de81febcc'
def git(*a):return subprocess.check_output(['git','-C',str(repo),*a])
def write(name,v):(out/name).write_text(json.dumps(v,indent=2)+'\n')
try:
 assert (base/'readbacks/s01-inherited-native-normal-a3/source.json').is_file(),'native_source_preparation_must_have_finished_before_metadata_fetch'
 before=git('rev-parse','HEAD')
 git('fetch','--no-recurse-submodules','https://github.com/aicommunity/Nmsdk.git',code,revision)
 analysis=out/'analysis';analysis.mkdir()
 with tarfile.open(fileobj=io.BytesIO(git('archive',code,'Scripts/StructTrain/TimeLearner'))) as tar:
  for m in tar:
   p=(analysis/m.name).resolve();assert analysis.resolve() in p.parents and not m.issym() and not m.islnk()
   if m.isdir():p.mkdir(parents=True,exist_ok=True)
   else:p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(tar.extractfile(m).read())
 with (out/'audit.log').open('xb') as log:
  r=subprocess.run([sys.executable,'-m','Scripts.StructTrain.TimeLearner.source_reference_audit','--root',str(repo),'--revision',revision,'--needle','source-n1-measured-refinement-normal-a1','--output',str(out/'audit.json')],cwd=analysis,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'),stdout=log,stderr=subprocess.STDOUT,timeout=3600)
 assert r.returncode==0
 raw=(out/'audit.json').read_bytes();result=json.loads(raw)
 assert result['root_revision']==revision and result['runtime_source_attested'] is False and result['absence_proves_unaffected'] is False
 assert git('rev-parse','HEAD')==before
 write('validation.json',{'kind':'published_source_reference_audit_validation','analysis_root':code,'root_revision':revision,'audit_sha256':hashlib.sha256(raw).hexdigest(),'matched_reports':len(result['report_references']),'matched_metadata_files':len(result['matches']),'unknown_metadata':len(result['uninspected_metadata']),'statistics':result['statistics'],'head_unchanged':True,'runtime_attestation':False,'scientific_verdict':None})
 write('terminal.json',{'execution':'completed','scientific_verdict':None})
 print((out/'validation.json').read_text(),flush=True)
except BaseException as e:
 write('exception.json',{'error':str(e),'traceback':traceback.format_exc()});raise
