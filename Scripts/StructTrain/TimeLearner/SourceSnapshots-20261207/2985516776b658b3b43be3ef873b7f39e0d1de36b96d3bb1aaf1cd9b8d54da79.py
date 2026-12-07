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
 R=O/'restored-primary';from Scripts.StructTrain.TimeLearner.native_characterization import audit_execution as audit_probe
 from Scripts.StructTrain.TimeLearner.probe_diagnostics import read_partial_probe,audit_recorded_wave_diagnostics
 bindings=load(R/'control-Git-bindings.json');assert len(bindings)==1;G=O/'verified-control-Git';G.mkdir()
 def git(*args):return subprocess.check_output(['git','-C',str(G),*args],stderr=subprocess.STDOUT,timeout=90)
 git('init','-q');packet=R/'control-Git/control-0.bundle';git('bundle','verify',str(packet));git('fetch','--no-recurse-submodules','--quiet',str(packet),'HEAD');head=git('rev-parse','FETCH_HEAD').decode().strip();assert head==bindings[0]['commit'];tracked=git('ls-tree','-r','--name-only',head).decode().splitlines();assert len(tracked)==bindings[0]['tracked_bytes_verified']
 for name in tracked:assert(R/'source-1'/name).read_bytes()==git('show',head+':'+name)
 declaration=load(R/'source-1/declaration.json');measurements=[]
 for case in declaration['cases']:
  if case['profile_id']not in ['fast3','asymrm_c1nf']:continue
  training=load(R/'source-1'/(case['topology']+'-original-job.json'))
  for i in range(4):
   N=R/'source-0'/(case['id']+'-input'+str(i))/'run/native';audit=audit_probe(N);assert audit['observation_complete']and not audit['observation_valid']and audit['model_unchanged']and audit['training_started']is False;packet=load(N/'probe_trial_1.json');obs,spec,frequency,samples,channels,quality=read_partial_probe(packet,N/'probe_trial_1.csv');diagnostic=audit_recorded_wave_diagnostics(obs,spec,samples,quality);channel=0 if case['topology']=='Branch'else i;assignment=next(a for a in obs['burst_assignments']if a['channel']==channel);waves=assignment['waves'];assert diagnostic['recorded_waves_checked']and assignment['validity']=='valid'and len(waves)==4;window=training['configuration']['windows'][i];selected=[w for w in waves if window['begin']<=w['time']-spec['begin']<=window['end']];assert len(selected)==1 and selected[0]==waves[i]
   measurements.append(dict(case=case['id'],profile_id=case['profile_id'],topology=case['topology'],input_index=i,raw_observation_complete=True,raw_peak_measurement_valid=False,recorded_waves=4,original_window=window,measured_assigned_peak=waves[i],original_window_contains_unique_assigned_wave=True,training_reference_not_certified=True));guard()
 assert len(measurements)==16
 for f in (R/'source-0').rglob('loaded-files.json'):
  for rec in load(f):
   actual=file_record(R/'actual-loaded-files'/rec['sha256']/Path(rec['path']).name);assert actual['size']==rec['size']and actual['sha256']==rec['sha256']
 original=catalogues['primary'];corrected=dict(original['receipt']);dependency=dict(corrected['SDK_dependency']);withdrawn=dependency.pop('portable_runtime_provenance_member');corrected['SDK_dependency']=dependency;correction=dict(field='SDK_dependency.portable_runtime_provenance_member',withdrawn_value=withdrawn,reason='Unverified guessed member locator; removed. Source catalogue SHA and original raw producer declaration are retained. SDK source was not restored by this reader.');corrected['metadata_corrections']=[correction];corrected['corrects_catalogue']=original['record'];corrected_path=arc/'experiments/2026-12-01/Elder-fast3-asymrm-16-cold-observations-full-primary-20261201-corrected.json';write(corrected_path,corrected);time.sleep(2);corrected_record=file_record(corrected_path)
 assert _source_snapshot(A,q['actor_commit'])==before
 report=dict(kind='timelearner_Elder_additional_profile_cold_native_burst_independent_reader',schema_version=1,source_catalogues=catalogues,corrected_source_catalogue=corrected_record,metadata_corrections=[correction],restorations=restorations,control_Git_sets_verified=1,observations_reaudited=16,measurements=measurements,raw_invalid_measurements_preserved=True,training_certificates_created=0,all_actual_loaded_bytes_verified=True,SDK_source_restored=False,new_native_model_calls=0,scientific_verdict=None);write(O/'report.json',report)
 files={'producer/request.json':C/'request.json','producer/worker.py':C/'worker.py'}
 for p in O.glob('*.json'):files['reader/'+p.name]=p
 body=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);receipt=dict(kind=report['kind'],schema_version=1,bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],corrected_source_catalogue=corrected_record,archive_members_verified=restorations['primary']['archive_members_verified'],observations_reaudited=16,control_Git_sets_verified=1,all_actual_loaded_bytes_verified=True,training_certificates_created=0,new_native_model_calls=0,scientific_verdict=None);friendly=arc/'experiments/2026-12-01'/(q['job_id']+'.json');raw=(json.dumps(receipt,indent=2,allow_nan=False)+chr(10)).encode('utf8');friendly.write_bytes(raw);time.sleep(2);record=file_record(friendly);assert record['size']==len(raw)and record['sha256']==hashlib.sha256(raw).hexdigest();guard();write(O/'terminal.json',dict(execution='completed',catalogue=record,receipt=receipt,new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc(),watchdog_errors=errors,no_Native_retry=True));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='Independent closed archive and 16 cold observations; no Native calls or training certificates.')
