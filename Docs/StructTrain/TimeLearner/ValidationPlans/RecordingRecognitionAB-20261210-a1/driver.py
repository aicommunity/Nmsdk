import os,sys,json,hashlib,struct,threading,traceback,shutil,time
from pathlib import Path
actor=Path('/media/user/Data/TimeLearnerRefactor/operators/recording-c93753c5-20261210-a1');sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.native_evidence import load,require
from Scripts.StructTrain.TimeLearner.runtime import file_record,applied_loader_environment,source_closure
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.native_process_policy import execute_native
from Scripts.StructTrain.TimeLearner.contained_process import inspect,stop
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
from Scripts.StructTrain.TimeLearner.physical_data_projection import project_physical_model_data
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job,audit_run_manifest
from Scripts.StructTrain.TimeLearner.recording_policy import default_policy,legacy_policy
from Scripts.StructTrain.TimeLearner.recording_performance import NativePerformanceCapture
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation,score_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.physical_threshold_proposal import CRITERION
from Scripts.StructTrain.TimeLearner.artifact_context import artifact_scope
base=Path('/media/user/Data/TimeLearnerRefactor');control=Path(__file__).resolve().parent;q=load(control/'request.json')
require(control==base/'controls'/q['job_id'] and file_record(Path(__file__))['sha256']==q['driver_sha256'],'recognition_ab_control')
require(file_record(control/'source-original.json')['sha256']==q['source_sha256'],'recognition_ab_source_bytes')
output=base/'jobs'/q['job_id'];out=base/'readbacks'/q['job_id'];require(not output.exists() and not out.exists(),'recognition_ab_fresh')
runtime=load(Path(q['runtime']));executable=Path(runtime['executable']['path']);sdk=Path(q['sdk'])
os.nice(10);os.sched_setaffinity(0,{sorted(os.sched_getaffinity(0))[-2]})
registry=Reservations.open_existing(base/'resource-reservations.sqlite3')
lease=registry.reserve(q['job_id'],[dict(path=str(p),access=a) for p,a in ((control,'read'),(actor,'read'),(sdk,'read'),(executable.parent,'write'),(output,'write'),(out,'write'))],
    ttl_seconds=3600,demands=dict(slots=1,memory_bytes=3*1024**3,disk_bytes=512*1024**2))
end=threading.Event();errors=[];current=[None]
def write(path,value):
    with path.open('x') as stream:json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')
def guard():
    while not end.wait(5):
        try:
            registry.heartbeat(lease['token'],ttl_seconds=3600)
            require(shutil.disk_usage(base).free>=16*1024**3,'recognition_ab_disk_floor')
            require(sum(_allocated_output_bytes(p) for p in (out,output))<=384*1024**2,'recognition_ab_output_budget')
        except BaseException as error:
            errors.append(str(error));p=current[0]
            if p is not None and (p/'contained/request.json').exists():stop(p/'contained')
            return
policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=2*1024**3,tasks=64,cooperative_capture=True)
def measured(process):return NativePerformanceCapture(process,executable)
def observation(o):
    digest=hashlib.sha256();count=0
    def values(v):
        digest.update(struct.pack('<Q',len(v)))
        for x in v:digest.update(struct.pack('<d',x))
    for frame in o['samples']:
        values([frame[k] for k in ('time','stimulus','lt_output','lt_potential')]);values(frame['soma'])
        values(frame['stimulus_history']);values(frame['spike_history']);count+=1
    return dict(metadata={k:v for k,v in o.items() if k!='samples'},samples=count,binary64_sha256=digest.hexdigest())
try:
    output.mkdir();out.mkdir();write(out/'reservation.json',lease);thread=threading.Thread(target=guard,daemon=True);thread.start()
    before_actor=_source_snapshot(actor,q['actor_commit']);before_sdk=source_closure(sdk)
    original=load(control/'source-original.json');source=project_physical_model_data(original)
    write(out/'source-projection.json',dict(original=file_record(control/'source-original.json'),source_boundary=source['source_boundary'],
        physical_data_sha256=source['sha256'],source_training_history_checked=False,training_certificate_transferred=False))
    data1=output/'data1.json';write(data1,source)
    convert=dict(kind='timelearner_native_physical_model_conversion_job',schema_version=1,implementation_id=source['implementation_id'],
        source_model_data=source,conversion_spec=dict(schema_version=1,mode='identity',resistance_bounds=[]),reference_amplitudes=[])
    convert['sha256']=sha(convert);path=output/'conversion-job.json';write(path,convert)
    target=output/'conversion';target.mkdir();current[0]=target/'process';capture=measured(current[0])
    with applied_loader_environment(runtime):
        result=execute_native(runtime,['--app-ini',runtime['app_ini']['path'],'--timelearner-physical-model-export',str(path),
            '--timelearner-output',str(target/'native')],executable.parent,target/'process',180,policy,monitor=capture)
    require(result['execution']=='completed' and result['all_processes_closed'] and result['runtime_provenance']=='loaded_files_captured','recognition_ab_conversion_failed')
    write(out/'conversion-process.json',result);write(out/'conversion-performance.json',capture.require_complete())
    model_path=target/'native/model.json';model=load(model_path);audit_physical_model_data(model,frozen=True)
    name=q['job_id']+'-trials';rows=[];pattern=model['configuration']['model']['initial_isi'];foil=list(pattern);foil[-1]+=0.01
    for reset in ('reset_per_trial','preserve_neuron_dynamics'):
        for label,p in (('target',pattern),('foil',foil)):
            rows.append(dict(run_id=name,trial_id=name+'-'+str(len(rows)),sample_id=label,label=label,pattern_isi=p,pattern_hash=sha(p),
                duration=0.15,maximum_samples=1000,reset_policy=reset,record_threshold_potential=True))
    job=dict(kind='timelearner_native_physical_model_evaluation_job',schema_version=1,owner_class='NNeuronTimeLearner',implementation_id=model['implementation_id'],
        source_model_data=model,maximum_model_ticks=4004,run_id=name,coverage_policy='per_trial_windows',criterion=CRITERION,trials=rows)
    job['sha256']=sha(job);path=output/'evaluation-job.json';write(path,job);runs={}
    for protocol,recording in (('legacy',legacy_policy()),('nmrec',default_policy())):
        target=output/protocol;current[0]=target/'process';capture=measured(current[0]);started=time.monotonic()
        run_job('physical-model-evaluate',path,model_path,Path(q['runtime']),target,180,process_policy=policy,recording_policy=recording,monitor=capture)
        wall=time.monotonic()-started;require(not errors and inspect(current[0]/'contained')['all_processes_closed'],'recognition_ab_native_open')
        checked=audit_run_manifest(target/'run-manifest.json');require(checked['run_evidence_consistent'],'recognition_ab_run_audit')
        with artifact_scope(target/'native'):
            spec,observations=load_physical_model_data_evaluation(target/'native/evaluation.json')
            scored=score_physical_model_data_evaluation(spec,observations,model)
            rows=[observation(o) for o in observations]
        runs[protocol]=dict(observations=rows,score=scored,performance=capture.require_complete(),job_wall_seconds=wall,
            manifest=file_record(target/'run-manifest.json'),physical_files=sum(p.is_file() for p in (target/'native').rglob('*')),
            physical_bytes=sum(p.stat().st_size for p in (target/'native').rglob('*') if p.is_file()))
        write(out/(protocol+'.json'),runs[protocol])
    require(runs['legacy']['observations']==runs['nmrec']['observations'],'recognition_ab_changed_sample_or_boundary')
    require(runs['legacy']['score']==runs['nmrec']['score'],'recognition_ab_changed_score')
    require(_source_snapshot(actor,q['actor_commit'])==before_actor and source_closure(sdk)==before_sdk,'recognition_ab_source_changed')
    require(file_record(Path(__file__))['sha256']==q['driver_sha256'] and file_record(control/'source-original.json')['sha256']==q['source_sha256'],'recognition_ab_input_changed')
    write(out/'terminal.json',dict(kind='nmsdk_recording_native_recognition_ab',schema_version=1,execution='completed',trials=4,native_jobs=3,
        identical_binary64_samples_and_histories=True,identical_metadata_and_scores=True,actual_LT_potential_recorded=True,
        no_extra_LT_membrane_requested=True,source_training_history_checked=False,training_certificate_transferred=False,
        performance_five_pairs_completed=False,monitor_errors=errors,full_R1_R4_acceptance=False,scientific_verdict=None))
except BaseException as error:
    if out.exists():write(out/'failure.json',dict(reason=str(error),traceback=traceback.format_exc(),scientific_verdict=None))
    raise
finally:
    end.set()
    if 'thread' in globals():thread.join(timeout=15)
    p=current[0]
    if p is None or not (p/'contained/request.json').exists() or inspect(p/'contained')['all_processes_closed']:
        registry.release(lease['token'],note='Owned recognition A/B and synchronous native groups closed')
