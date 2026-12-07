from pathlib import Path
import ctypes,datetime,hashlib,json,os,sys,traceback,uuid
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('C:/Projects/TimeLearnerWorker');A=B/'source-generated-catalogue-20261130';sys.path.insert(0,str(A));O=B/'jobs'/q['job_id']
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve

def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
assert not O.exists()and file_record(C/'worker.py')['sha256']==q['worker_sha256'];O.mkdir()
try:
 api,k=_kernel();whole=api.create_job(None,'Local\\TimeLearnerPublish-'+str(uuid.uuid4()));api.check(whole);limits=api.Limits();limits.basic.flags=0x200|0x8;limits.basic.processes=16;limits.job_memory=1024**3;api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()));h=k.OpenProcess(0x101000,False,os.getpid())
 try:write(O/'owner.json',dict(pid=__import__('os').getpid(),**api.identity(h)))
 finally:k.CloseHandle(h)
 source=B/'jobs/Jump12-PostTune4-independent-replay14-20261130-r4';oldC=B/'controls/Jump12-PostTune4-independent-replay14-20261130-r4';assert not live(api,k,load(source/'owner.json'))
 terminal=load(source/'terminal.json');report=load(source/'transaction-independent-audits.json');assert terminal['independent_transaction_reports_verified']==report['observed_reports']==48 and report['observed_sources']==4
 packed=load(source/'published-audit/bundle.json');assert packed['archive_sha256']==file_record(source/'published-audit/primary.tar.xz')['sha256']
 archive=Path('//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive');assert hashlib.sha256((archive/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189'
 bundle=store(source/'published-audit/bundle.json',archive);primary=store(source/'published-audit/primary.tar.xz',archive);resolve(bundle,archive);resolve(primary,archive)
 summary={}
 for r in report['transactions']:
  s=summary.setdefault(r['source'],dict(reports=0,modes={},statuses={}));s['reports']+=1;s['modes'][r['mode']]=s['modes'].get(r['mode'],0)+1;s['statuses'][r['status']]=s['statuses'].get(r['status'],0)+1
 receipt=dict(kind='timelearner_independent_native_PostTune_corpus_acceptance',schema_version=1,source_primary=load(oldC/'source-archive.json'),bundle=bundle,primary=primary,members=len(packed['members']),restored_native_primary_members=6872,native_JUnit_passed=4,independent_sources_audited=4,independent_transactions_audited=48,per_source=summary,root_reader_origin=load(oldC/'request.json')['corpus_reader_origin'],source_unchanged=True,new_native_model_calls=0,scientific_M4_matrix=False,fixture_M=2,fixture_duration_seconds=.03,stage8_complete=False,scientific_verdict=None,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
 friendly=archive/'experiments/2026-11-30/Jump12-PostTune-native4-independent-replay14-20261130.json';write(friendly,receipt);assert load(friendly)==receipt
 write(O/'terminal.json',dict(execution='completed',receipt=receipt,friendly=file_record(friendly),audit_file=file_record(source/'transaction-independent-audits.json'),terminal_file=file_record(source/'terminal.json'),publication_token='InteractiveToken User/Highest',source_unchanged=True,new_native_model_calls=0))
except BaseException as e:
 write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),source_retained=True,new_native_model_calls=0));raise
