from pathlib import Path,PureWindowsPath
import datetime,gc,hashlib,json,os,shutil,subprocess,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A));arc=Path(q['archive']);os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc)
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES,create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write(chr(10))
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists()
assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256']
assert shutil.disk_usage(B).free>=q['minimum_free_bytes']+q['maximum_output_bytes']
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(arc,'read'),(O,'write')]]),ttl_seconds=900,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=q['maximum_output_bytes']));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);started=time.monotonic();stop=threading.Event();errors=[];lock=threading.Lock()
def guard():
 if errors:raise RuntimeError('reader_watchdog_previously_failed:'+repr(errors))
 if time.monotonic()-started>18000:raise RuntimeError('reader_wall_budget')
 if(C/'cancel.request').exists():raise RuntimeError('reader_cancel_requested')
 if shutil.disk_usage(B).free<q['minimum_free_bytes']:raise RuntimeError('reader_disk_floor')
 if _allocated_output_bytes(O)>q['maximum_output_bytes']:raise RuntimeError('reader_output_budget')
 with lock:pool.heartbeat(lease['token'],ttl_seconds=900)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:
   errors.append(dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc()));write(O/'watchdog-failure.json',errors[-1]);import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 restorations={};catalogues={}
 for role,item in q['catalogues'].items():
  p=arc/item['relative'];record=file_record(p);assert record['sha256']==item['sha256'];cat=load(p);catalogues[role]=dict(record=record,receipt=cat);packet=O/('packet-'+role);packet.mkdir();shutil.copyfile(resolve(cat['bundle'],arc),packet/'bundle.json');write(packet/'primary.tar.xz.archive.json',cat['primary']);proof=restore_native_bundle(packet/'bundle.json',O/('restored-'+role),compatibility=RETAIN_ALIASES);assert proof['archive_members_verified']==cat['members'];restorations[role]=proof;write(O/('restoration-'+role+'.json'),proof);guard()
 import xml.etree.ElementTree as ET
 R=O/'restored-primary';report=load(R/'fixture/report.json');assert report['fresh_process_import_checked']and report['general_suite_without_external_archives_skips_explicit_import_cases']and report['tests']==3 and report['failures']==report['skipped']==0;rows=[]
 for name in ['AsymRmD001C1e9F2000','TauH0C25e11F2000','SymInhC1e9F2000']:
  root=R/'fixture'/name;tests=ET.parse(root/'tests.xml').getroot().findall('.//testcase');assert len(tests)==1 and tests[0].get('name')==name and not tests[0].findall('failure')and not tests[0].findall('error')and not tests[0].findall('skipped');result=load(root/'process-result.json');assert result['execution']=='completed'and result['all_processes_closed']and result['runtime_provenance']=='loaded_files_captured';rows.append(dict(name=name,test=file_record(root/'tests.xml')))
 root=R/'fixture/default-suite-without-external-archives';tests=ET.parse(root/'tests.xml').getroot().findall('.//testcase');assert len(tests)==3 and all(t.findall('skipped')and not t.findall('failure')and not t.findall('error')for t in tests);assert load(root/'process-result.json')['execution']=='completed';assert _source_snapshot(A,q['actor_commit'])==before
 proof=dict(kind='timelearner_additional_profile_import_opt_in_independent_reader',schema_version=1,source_catalogues=catalogues,restorations=restorations,explicit_fresh_import_tests_passed=3,unexpected_skips_in_explicit_imports=0,expected_absent_archive_skips_checked=3,fixture_source_commit=report['fixture_root_commit'],whole_archive_bytes_verified=True,unique_primary_modified=False,new_native_model_calls=0,scientific_verdict=None);write(O/'report.json',proof)
 files={'producer/request.json':C/'request.json','producer/worker.py':C/'worker.py'}
 for p in O.glob('*.json'):files['reader/'+p.name]=p
 body=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);receipt=dict(kind=proof['kind'],schema_version=1,bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],source_catalogues={k:v['record']for k,v in catalogues.items()},archive_members_verified=sum(r['archive_members_verified']for r in restorations.values()),full_primary_audit_passed=True,explicit_fresh_import_tests_passed=3,expected_absent_archive_skips_checked=3,new_native_model_calls=0,scientific_verdict=None);friendly=arc/'experiments/2026-11-30'/(q['job_id']+'.json');raw=(json.dumps(receipt,indent=2,allow_nan=False)+chr(10)).encode('utf8');friendly.write_bytes(raw);time.sleep(2);record=file_record(friendly);assert record['size']==len(raw)and record['sha256']==hashlib.sha256(raw).hexdigest();guard();write(O/'terminal.json',dict(execution='completed',catalogue=record,receipt=receipt,new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc(),watchdog_errors=errors,no_Native_retry=True));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='Independent closed archive/model response reader; no Native calls.')
