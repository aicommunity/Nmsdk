from pathlib import Path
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
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(arc,'read'),(O,'write')]]),ttl_seconds=900,demands=dict(slots=1,memory_bytes=6*1024**3,disk_bytes=q['maximum_output_bytes']));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);started=time.monotonic();stop=threading.Event();errors=[];lock=threading.Lock()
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
 R=O/'restored-primary';import csv,math,xml.etree.ElementTree as ET
 xml=ET.parse(R/'fixture/tests.xml').getroot();testcases=xml.findall('.//testcase');assert len(testcases)==8 and all(not c.findall('failure')and not c.findall('error')and not c.findall('skipped')for c in testcases)
 profile_files=sorted((R/'fixture/profiles').glob('*.csv'));assert len(profile_files)==48;comparisons=[];covered=set()
 for a in profile_files:
  if not a.name.endswith('-legacy.csv'):continue
  b=a.with_name(a.name[:-len('-legacy.csv')]+'-private.csv');assert b in profile_files
  protocol=int(a.stem.split('-')[-2]);branch='-Branch-'in a.name;name=a.name.rsplit('-Branch-'if branch else'-Classic-',1)[0];covered.add((name,branch));columns=8 if branch else 17
  with a.open(newline='')as f:ra=list(csv.reader(f))
  with b.open(newline='')as f:rb=list(csv.reader(f))
  assert ra[0]==rb[0]and len(ra[0])==columns and ra[0][:3]==['time','actual_exc','actual_inh']and ra[0][-2:]==['lt_potential','lt_output']and len(ra)==len(rb)==2001
  maxima=[0.]*columns;peaks=[0.]* (1 if branch else 4)
  for tick,(x,y)in enumerate(zip(ra[1:],rb[1:])):
   assert len(x)==len(y)==columns;x=list(map(float,x));y=list(map(float,y));assert all(math.isfinite(v)for v in x+y)
   assert abs(x[0]-tick/2000)<=1e-12
   e=(20<=tick<22)or(protocol>0 and any(lo<=tick<lo+2 for lo in[180,500,980]));h=protocol==2 and any(lo<=tick<lo+2 for lo in[100,580]);assert x[1]==y[1]==float(e)and x[2]==y[2]==float(h)
   for c in range(columns):maxima[c]=max(maxima[c],abs(x[c]-y[c]))
   for s in range(len(peaks)):peaks[s]=max(peaks[s],abs(x[3+3*s]-float(ra[1][3+3*s])))
  assert max(maxima)<=1e-12 and max(peaks)>1e-6
  comparisons.append(dict(profile=name,topology='Branch'if branch else'Classic',protocol=protocol,samples=2000,columns=columns,max_absolute_error=max(maxima),soma_response_amplitudes=peaks,legacy=file_record(a),private=file_record(b)));guard()
 assert len(covered)==8 and len(comparisons)==24
 loaded=load(R/'fixture/process/loaded-files.json')
 for rec in loaded:
  actual=file_record(R/'actual-loaded-files'/rec['sha256']/Path(rec['path']).name);assert actual['size']==rec['size']and actual['sha256']==rec['sha256']
 assert _source_snapshot(A,q['actor_commit'])==before
 report=dict(kind='timelearner_legacy_private_profile_waveforms_independent_reader',schema_version=1,source_catalogues=catalogues,restorations=restorations,tests_checked=8,skipped=0,comparisons=comparisons,waveform_traces_recomputed=48,all_soma_compartments_and_channel_outputs_included=True,actual_input_timing_verified=True,all_actual_loaded_bytes_verified=True,SDK_source_restored=False,new_native_model_calls=0,new_training_results=0,scientific_verdict=None);write(O/'report.json',report)
 files={'producer/request.json':C/'request.json','producer/worker.py':C/'worker.py'}
 for p in O.glob('*.json'):files['reader/'+p.name]=p
 body=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);receipt=dict(kind=report['kind'],schema_version=1,bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],source_catalogue=catalogues['primary']['record'],archive_members_verified=restorations['primary']['archive_members_verified'],tests_checked=8,waveform_traces_recomputed=48,all_actual_loaded_bytes_verified=True,new_native_model_calls=0,new_training_results=0,scientific_verdict=None);friendly=arc/'experiments/2026-12-01'/(q['job_id']+'.json');raw=(json.dumps(receipt,indent=2,allow_nan=False)+chr(10)).encode('utf8');friendly.write_bytes(raw);time.sleep(2);record=file_record(friendly);assert record['size']==len(raw)and record['sha256']==hashlib.sha256(raw).hexdigest();guard();write(O/'terminal.json',dict(execution='completed',catalogue=record,receipt=receipt,new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc(),watchdog_errors=errors,no_Native_retry=True));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='Independent closed archive and 48 CSV waveform comparisons; no Native calls.')
