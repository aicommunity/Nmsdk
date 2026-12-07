from pathlib import Path
import gzip,hashlib,json,math,os,shutil,subprocess,sys,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
actor=Path('/home/user/timelearner-refactor/operators/linux-recognition-owner-fr475');sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store
registry=lease=None
def write(p,z):
 with p.open('x',encoding='utf-8')as f:json.dump(z,f,indent=2,allow_nan=False);f.write('\n')
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 before=_source_snapshot(actor,'feb18fe2f17bc4616938a0187b848607ed58a7dc');write(out/'source-before.json',before);assert shutil.disk_usage(out).free>4*1024**3+256*1024**2
 registry=Reservations.open_existing(Path('/home/user/timelearner-refactor/resource-reservations.sqlite3'));lease=registry.reserve('Elder-Branch-Rs-event-alignment-fr962',[dict(path=str(p),access=a)for p,a in[(actor,'read'),(c,'read'),(out,'write')]],ttl_seconds=900,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=256*1024**2));write(out/'reservation.json',lease)
 nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');assert json.loads((nas/'archive.root.json').read_bytes())['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive';inputs=nas/q['inputs'];raw=(inputs/'manifest.json').read_bytes();assert(len(raw),hashlib.sha256(raw).hexdigest())==(3192,'8938931f3d4a14b76f3fb8665113397f5bf1e34adf7677df08fac8d21b9d2374');manifest=json.loads(raw)
 def read(name):
  r=manifest[name];p=inputs/r['stored_name'];assert p.parent==inputs;compressed=p.read_bytes();assert(len(compressed),hashlib.sha256(compressed).hexdigest())==(r['compressed_bytes'],r['compressed_sha256']);data=gzip.decompress(compressed);assert(len(data),hashlib.sha256(data).hexdigest())==(r['bytes'],r['sha256']);return json.loads(data)
 report=read('report.json');assert report['protocol']=='historical_same_matrix'and report['trial_count']==8 and report['counts']['TP']==1 and report['counts']['FP']==6 and report['counts']['TN']==1
 timing=report['timing_summary'];binding=report['primary_binding']['files'];rows=[];seen=set()
 for name in ['execution.json','evaluation.json']:read(name)
 for i in range(8):
  name='trial-'+str(i)+'.json';o=read(name);assert {k:manifest[name][k]for k in ['bytes','sha256']}==binding[name];assert o['schema_version']==2 and o['kind']=='native_recognition_trial'and o['valid']is True and o['complete']is True and o['censored']is False and o['reason']=='window_closed'and o['model_before']==o['model_after']==report['model_revision'];identity=(o['run_id'],o['trial_id']);assert identity not in seen;seen.add(identity)
  expected=next(x for x in timing['trials']if x['trial_id']==o['trial_id']);assert expected['native_spike_times']==o['spike_times']and expected['sample_id']==o['sample_id']and expected['label']==o['label'];assert o['stimulus_times'][0]==expected['first_actual_input']and o['stimulus_times'][-1]==expected['last_actual_input']
  times=o['stimulus_times'];spikes=o['spike_times'];assert len(times)==4 and all(math.isfinite(x)for x in times+spikes)and all(b>a for a,b in zip(times,times[1:]));assert len(spikes)==o['spike_count'];assert o['frequency_hz']==2000
  gaps=[b-a for a,b in zip(times,times[1:])];events=[]
  for spike in spikes:
   preceding=[j for j,t in enumerate(times)if t<=spike];assert preceding;index=preceding[-1];events.append(dict(spike_seconds=spike,latest_preceding_input_index=index,latest_preceding_input_seconds=times[index],lag_seconds=spike-times[index],preceding_input_interval_seconds=None if index==0 else times[index]-times[index-1],before_last_input=spike<times[-1]))
  rows.append(dict(sample_id=o['sample_id'],label=o['label'],classification=expected['declared_classification'],actual_input_times_seconds=times,actual_intervals_seconds=gaps,actual_events=events,native_observation_sha256=manifest[name]['sha256']))
 result=dict(kind='posthoc_actual_native_event_alignment',schema_version=1,rows=rows,input_manifest_sha256=hashlib.sha256(raw).hexdigest(),source_model_revision=report['model_revision'],source_counts_unchanged=report['counts'],threshold_unchanged=report['threshold'],source_protocol_unchanged=report['protocol'],dt_seconds=.0005,causal_assignment_claimed=False,new_response_criterion=False,new_Train=False,new_native_model_run=False,full_model_history_audit_repeated=False,consistency_scope='exact primary hashes bound by the existing full audit report and actual event records; no renewed native provenance attestation',scientific_verdict=None)
 write(out/'event-alignment.json',result);assert _source_snapshot(actor,'feb18fe2f17bc4616938a0187b848607ed58a7dc')==before;write(out/'source-after.json',before)
 files={name:out/name for name in ['owner.json','source-before.json','source-after.json','event-alignment.json']};files['inputs-manifest.json']=inputs/'manifest.json'
 loaded=loaded_process_files(os.getpid(),Path(sys.executable));write(out/'loaded-files.json',loaded);files['loaded-files.json']=out/'loaded-files.json'
 for r in loaded:
  p=Path(r['path']);assert file_record(p)==r;files['actual-analysis-loaded-bytes/'+r['sha256']]=p
 for name in subprocess.check_output(['git','-C',str(c),'ls-tree','-r','--name-only','HEAD']).decode().splitlines():assert(c/name).read_bytes()==subprocess.check_output(['git','-C',str(c),'show','HEAD:'+name]);files['controls/'+name]=c/name
 bundle=out/'controls.bundle';subprocess.run(['git','-C',str(c),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True);subprocess.run(['git','-C',str(c),'bundle','verify',str(bundle)],check=True,capture_output=True);files['controls.bundle']=bundle
 create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True)
 catalog=dict(kind='Elder_Branch_Rs_posthoc_event_alignment',schema_version=1,objects={name:store(out/'packed'/name,nas)for name in ['bundle.json','primary.tar.xz']},inputs=q['inputs'],controls_commit=subprocess.check_output(['git','-C',str(c),'rev-parse','HEAD']).decode().strip(),actual_trials_analysed=8,new_Train=False,new_response_criterion=False,causal_assignment_claimed=False,full_model_history_audit_repeated=False,scientific_verdict=None)
 local=out/'catalog.json';write(local,catalog);reference=store(local,nas);target=nas/'experiments/2026-11-28/Elder-Branch-Rs-event-alignment-fr962.json';assert not target.exists();target.write_bytes(local.read_bytes());assert target.read_bytes()==local.read_bytes();write(out/'terminal.json',dict(execution='completed',validity='valid',catalog_reference=reference,actual_trials_analysed=8,new_Train=False,scientific_verdict=None))
except BaseException as error:write(out/'failure.json',dict(error=str(error),traceback=traceback.format_exc(),scientific_verdict=None));raise
finally:
 if lease is not None:registry.release(lease['token'],note='Posthoc alignment of already recorded native events only; no new Train, model run or causal attribution')
