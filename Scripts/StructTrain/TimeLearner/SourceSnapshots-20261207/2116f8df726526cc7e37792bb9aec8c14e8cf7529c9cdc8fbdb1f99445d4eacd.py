from pathlib import Path
import ctypes,datetime,gc,hashlib,json,os,shutil,sys,time,traceback,uuid
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('C:/Projects/TimeLearnerWorker');A=Path(q['actor']);sys.path.insert(0,str(A));O=B/'jobs'/q['job_id']
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.windows_cold_frequency_matrix import live_output_bytes
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
from Scripts.StructTrain.TimeLearner.learned_evidence import load_case
from Scripts.StructTrain.TimeLearner.posttune_transaction_evidence import audit_posttune_transaction

def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
assert not O.exists() and file_record(C/'worker.py')['sha256']==q['worker_sha256']
api,k=_kernel();mem=api.Memory();mem.length=ctypes.sizeof(mem);api.check(api.memory_status(ctypes.byref(mem)));assert mem.available_physical>=12*1024**3
whole=api.create_job(None,'Local\\TimeLearnerPostTuneReadback-'+str(uuid.uuid4()));api.check(whole);limits=api.Limits();limits.basic.flags=0x200|0x8;limits.basic.processes=64;limits.job_memory=8*1024**3;api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()))
O.mkdir();h=k.OpenProcess(0x101000,False,os.getpid())
try:write(O/'owner.json',dict(pid=os.getpid(),**api.identity(h)))
finally:k.CloseHandle(h)
start=time.monotonic()
def guard():assert time.monotonic()-start<14400 and shutil.disk_usage(B).free>=32*1024**3 and live_output_bytes(O)<=8*1024**3 and not(C/'cancel.request').exists()
try:
 before=_source_snapshot(A,q['actor_commit']);write(O/'source-before.json',before)
 archive=Path('//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive');assert hashlib.sha256((archive/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189'
 catalog=load(C/'source-archive.json');assert catalog['members']==q['expected_members']and catalog['expected']==catalog['observed']==4
 prior=B/'jobs'/q['previous_failed_reader'];assert not live(api,k,load(prior/'owner.json'));assert 'st_blocks' in load(prior/'failure.json')['reason'];assert file_record(prior/'bundle.json')['sha256']==catalog['bundle']['sha256'] and file_record(prior/'primary.tar.xz')['sha256']==catalog['primary']['sha256'];shutil.copyfile(prior/'bundle.json',O/'bundle.json')
 restoration=load(prior/'restoration.json');write(O/'restoration.json',restoration);assert restoration['archive_members_verified']==q['expected_members'] and restoration['retained_regular_files']==q['expected_members'];guard()
 root=prior/'restored';native=root/'primary/native4';spec=load(native/'specification.json');inventory=audit_junit(native/'native.xml',spec['expected_test_ids']);assert inventory['expected']==inventory['observed']==4 and inventory['assertion_status']=='passed';write(O/'junit-independent-audit.json',inventory)
 members=load(O/'bundle.json')['members'];seen=set()
 for p in root.rglob('*'):
  assert not p.is_symlink() and not p.is_junction()
  if p.is_file():
   rel=p.relative_to(root).as_posix();r=file_record(p);assert members[rel]==dict(bytes=r['size'],sha256=r['sha256']);seen.add(rel)
 assert seen==set(members)
 primary=native/'native';sources=sorted(primary.glob('*_learned_state.json'));assert len(sources)==4
 results=[]
 for path in sources:
  package=load(path);prefix=path.name[:-len('_learned_state.json')];case=load_case(path);sha=package['sha256'];del package;gc.collect();count=0
  for p in sorted(primary.glob(prefix+'_post_tune_*.json')):
   report=load(p)
   if report.get('kind')!='native_post_tune_transaction':continue
   assert report['source_recognition']['source_solo']['sha256']==sha
   audit=audit_posttune_transaction(report,case);assert audit['recorded_search_consistent']
   results.append(dict(source=path.name,file=p.name,mode=report['mode'],metric=report['metric'],status=report['status'],audit=audit));count+=1;del report,audit;gc.collect();guard()
  assert count==12,(prefix,count);del case;gc.collect()
 assert len(results)==48;write(O/'transaction-independent-audits.json',results)
 bundle=load(O/'bundle.json');members=bundle['members'];found={}
 for p in root.rglob('*'):
  assert not p.is_symlink()and not p.is_junction()
  if p.is_file():
   rel=p.relative_to(root).as_posix();r=file_record(p);assert members[rel]==dict(bytes=r['size'],sha256=r['sha256']);found[rel]=True
 assert set(found)==set(members)and _source_snapshot(A,q['actor_commit'])==before;write(O/'source-after.json',before);guard()
 write(O/'terminal.json',dict(execution='completed',primary_members_verified=len(found),expected_native_tests=4,observed_native_tests=4,independent_transaction_reports_verified=48,native_cases=4,source_unchanged=True,restoration_scope='regular bytes; archived native runtime not executed',new_native_model_calls=0,fixture_M=2,fixture_duration_seconds=.03,scientific_M4_matrix=False,stage8_complete=False,scientific_verdict=None,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
 write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),source_archives_retained=True,new_native_model_calls=0,no_automatic_native_retry=True));raise
