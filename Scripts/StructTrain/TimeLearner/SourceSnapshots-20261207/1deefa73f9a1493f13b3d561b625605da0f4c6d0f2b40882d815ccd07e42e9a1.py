from pathlib import Path
import datetime, hashlib, json, os, shutil, subprocess, sys, time, traceback
sys.dont_write_bytecode = True
C = Path(__file__).resolve().parent
q = json.loads((C/'request.json').read_bytes())
B, A = Path(q['base']), Path(q['actor'])
O = B/'readbacks'/q['job_id']
sys.path.insert(0, str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record, source_closure
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot, _allocated_output_bytes
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations, coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.prepared_physical_export import prepare_conversion, prepare_threshold, run as edit_run
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job
from Scripts.StructTrain.TimeLearner.linux_physical_recognition_sequence import job_for
from Scripts.StructTrain.TimeLearner.physical_threshold_proposal import propose_physical_same_matrix_threshold
from Scripts.StructTrain.TimeLearner.job_source_transport import TRANSPORT
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.condition import ConditionSpec, artifact

def load(p): return json.loads(p.read_bytes())
def write(p, value): return write_json_record(p, value, output_root=O)['file']
def primary(p, value):
    with p.open('x', encoding='utf8') as f:
        json.dump(value, f, indent=2, allow_nan=False); f.write(chr(10)); f.flush(); os.fsync(f.fileno())
def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def require(value, reason):
    if not value: raise RuntimeError(reason)
def git_controls(k, message):
    (k/'.gitattributes').write_bytes(b'* -text\n')
    for args in [['init','-q'],['add','.'],['-c','user.name=TimeLearner','-c','user.email=timelearner@local','commit','-qm',message]]:
        p = subprocess.run(['git','-C',str(k),*args], capture_output=True, text=True)
        require(p.returncode == 0, 'control_git_failure:'+p.stderr)
    return subprocess.check_output(['git','-C',str(k),'rev-parse','HEAD'], text=True).strip()

require(file_record(C/'worker.py')['sha256'] == q['worker_sha256'], 'worker_changed')
require(file_record(C/'patterns.json')['sha256'] == q['patterns_sha256'], 'patterns_changed')
require(not O.exists(), 'new_output_required')
audit_terminal = Path(q['audit_directory'])/'terminal.json'
audit_record = file_record(audit_terminal)
require(file_record(C/'worker.py')['sha256'] == q['recognition_worker_sha256'], 'recognition_worker_changed')
source = load(audit_terminal)
require(source['execution']=='completed','closed_preservation_required')
receipt=source['receipt']
require(receipt['kind']=='timelearner_Branch_Rs_candidate24_timeout_retained_primary' and receipt['source_group_reobserved_closed'] and receipt['source_control_commit']==q['original_source_control_commit'] and receipt['original_execution']=='timeout' and receipt['original_runtime_provenance']=='incomplete_loaded_files' and receipt['execution_document_missing'] and receipt['new_Native_calls']==0,'retained_timeout_scope_changed')
catalogue=Path(source['catalogue']['path']);require(file_record(catalogue)==source['catalogue'] and source['catalogue']['sha256']==q['source_catalogue_sha256'],'preserved_catalogue_changed')
from Scripts.StructTrain.TimeLearner.external_archive import resolve
archive=Path(q['archive']);require(hashlib.sha256((archive/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'],'archive_marker_changed');resolve(receipt['bundle'],archive);resolve(receipt['primary'],archive)
projection=receipt['physical_projection'];require(projection['source_boundary']['kind']=='timelearner_stopped_state' and projection['source_boundary']['schema_version']==8 and projection['training_certificate_transferred']is False,'data_projection_role_changed')
cases=[dict(profile_id='recovered_actual_model',training_outcome='unknown_after_external_timeout',completed_boundary=None,physical_DATA=projection)]
patterns = load(C/'patterns.json')
require(len(patterns) == 8 and sum(v['label'] == 'target' for v in patterns) == 1, 'eight_pattern_matrix_required')
runtime = Path(q['runtime']); rt_record = file_record(runtime)
require(rt_record['sha256'] == q['runtime_sha256'], 'runtime_changed')
sdk = Path(q['sdk']); runtime_value = load(runtime)
require(source_closure(sdk) == runtime_value['source_closure'], 'compiled_SDK_changed')
require(receipt['declared_runtime_and_SDK_sources_retained']and not receipt['classification_performed'],'retained_actual_model_only')
snapshot = _source_snapshot(A, q['actor_commit'])
require(shutil.disk_usage(B).free >= q['minimum_free_bytes'] + q['maximum_new_bytes'], 'whole_output_disk_admission')
pool = Reservations.open_existing(B/'resource-reservations.sqlite3')
require(pool.capacity['slots'] == 1 and pool.capacity['memory_bytes'] >= 10*1024**3, 'quantity_capacity_changed')
O.mkdir()
write(O/'owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],
    boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(), unit=q['unit']))
begun = time.monotonic(); owned_outputs = [O]; results = []; immutable = {str(audit_terminal):audit_record, str(catalogue):source['catalogue'], str(runtime):rt_record}
lease = None

def progress(profile, phase):
    (O/'progress.json').write_text(json.dumps(dict(profile_id=profile, phase=phase, UTC=now()))+'\n')
def check():
    require(not (C/'cancel.request').exists(), 'cancelled')
    require(time.monotonic()-begun < q['whole_wall_seconds']-120, 'whole_wall_budget')
    require(shutil.disk_usage(B).free >= q['minimum_free_bytes'], 'declared_worker_disk_floor')
    require(sum(_allocated_output_bytes(p) for p in owned_outputs if p.exists()) <= q['maximum_new_bytes'], 'whole_output_budget')
def reserve(key, extra, memory, disk):
    requests = [dict(path=str(p), access=a) for p,a in [(A,'read'),(C,'read'),(sdk,'read'),(runtime.parent,'read'),
        (Path(runtime_value['executable']['path']).parent,'read'),(audit_terminal.parent,'read'),(catalogue.parent,'read'),(O,'write')]]
    requests.extend(extra)
    return pool.reserve(key, coalesce_resource_requests(requests), ttl_seconds=q['native_evaluation_wall_seconds']+600,
        demands=dict(slots=1, memory_bytes=memory, disk_bytes=disk))

def condition_record(directory, phase, job, model, solo_record):
    payloads=dict(algorithm=dict(implementation_id=model['implementation_id'],native_executable_sha256=runtime_value['executable']['sha256']),
        model_spec=dict(physical_model_revision=model['model_revision']),storage_profiles=dict(physical_model_document_sha256=model['sha256']),
        initial_state=dict(source_solo_sha256=solo_record['sha256']),training_plan=dict(new_training=False,original_training_outcome=case['training_outcome'],completed_boundary=case['completed_boundary'],diagnostic_evaluation_of_actual_stopped_model=True),
        input_data=dict(patterns=patterns),presentation_protocol=dict(frequency_hz=2000,duration_seconds=2.,reset_policy='reset_per_trial'),
        calibration_spec=dict(protocol='historical_same_matrix',one_candidate=True,actual_confirmation_required=True),
        evaluation_spec=dict(criterion=job['criterion'],coverage_policy=job['coverage_policy'],effective_model_revision=model['model_revision']),
        execution_policy=dict(native_memory_bytes=8*1024**3,native_wall_seconds=q['native_evaluation_wall_seconds'],automatic_retry=False),
        randomness_spec=dict(stochastic_source_declared=False))
    artifacts={key:artifact(key,value) for key,value in payloads.items()}
    condition=ConditionSpec(controller_version=2,amplitude_goal='captured_per_input',**{key:value['sha256'] for key,value in artifacts.items()})
    condition.resolve({v['sha256']:v for v in artifacts.values()})
    require(ConditionSpec.loads(condition.dumps())==condition,'condition_roundtrip_failed')
    write(directory/(phase+'-condition.json'),dict(condition=condition.to_object(),fingerprint=condition.fingerprint,artifacts=artifacts,descriptor_integrity_only=True,scientific_verdict=None))
    return condition.fingerprint

try:
    for case in cases:
        pid = case['profile_id']; R = O/pid; R.mkdir(); phases = []
        require(case['training_outcome']=='unknown_after_external_timeout'and case['completed_boundary']is None,'do_not_invent_source_Train_completion')
        solo_rec = case['physical_DATA']['output']; solo = Path(solo_rec['path'])
        require(file_record(solo) == solo_rec, 'actual_Train_projection_changed')
        immutable[str(solo)] = solo_rec
        active = None; candidate = None
        for phase in ['conversion','baseline','threshold','confirmation','frozen-test']:
            check(); progress(pid, phase); key = q['job_id']+'-'+pid+'-'+phase
            if phase == 'threshold' and candidate['status'] != 'candidate':
                phases.append(dict(phase='calibration', status=candidate['status'], candidate=candidate)); break
            if phase in ('conversion','threshold'):
                k = B/'requests'/key; inputs = B/'readbacks'/(key+'-inputs'); output = B/'readbacks'/key
                owned_outputs.extend([k, inputs, output])
                lease = reserve(key+'-preparation', [dict(path=str(v),access=a) for v,a in [(solo.parent,'read'),(k,'write'),(inputs,'write')]], 1024**3, 64*1024**2)
                try:
                    plan = dict(kind='timelearner_prepared_physical_'+('conversion' if phase=='conversion' else 'threshold')+'_plan',
                        schema_version=1, source_data=solo_rec if phase=='conversion' else file_record(base), runtime_manifest=rt_record,
                        sdk_source=str(sdk), python_source=str(A), controls=str(k), inputs=str(inputs), output=str(output), job_id=key)
                    if phase=='conversion': plan.update(conversion_spec=dict(schema_version=1,mode='identity',resistance_bounds=[]),reference_amplitudes=[])
                    else: plan['threshold'] = candidate['threshold']
                    plan_path = R/(phase+'-plan.json'); write(plan_path,plan)
                    (prepare_conversion if phase=='conversion' else prepare_threshold)(plan_path)
                    spec = load(k/'specification.json'); spec['disk']['minimum_free_bytes'] = q['minimum_free_bytes']
                    spec['maximum_wall_seconds'] = q['native_edit_wall_seconds']
                    (k/'specification.json').write_text(json.dumps(spec,indent=2)+'\n')
                    control_sha = git_controls(k,'Native '+phase+' of actual '+pid+' stopped '+q['algorithm_family']+' model; source training status retained')
                finally:
                    pool.release(lease['token'],note='Preparation ended; production edit runner reserves the sole slot.'); lease=None
                edit_run(k)
                terminal = load(output/'terminal.json')
                require(terminal['physical_roundtrip_verified'] and not terminal['training_certificate_transferred'], 'native_roundtrip_not_verified')
                require(inspect(output/'process/contained')['all_processes_closed'], 'edit_group_not_closed')
                exported = output/'native/model.json'
                phases.append(dict(phase=phase, native_terminal=file_record(output/'terminal.json'), controls_commit=control_sha, physical_DATA=file_record(exported)))
                if phase=='conversion': base = exported
                else: active = exported
                continue
            data = base if phase=='baseline' else active
            data_record = file_record(data); model = load(data)
            if phase=='baseline': require(audit_physical_model_data(model,frozen=True)['effective_threshold']==100.,'actual_nonspiking_baseline_threshold100_required')
            job = job_for(dict(q=dict(job_id=q['job_id']+'-'+pid,patterns=patterns)),phase,model)
            jp = R/(phase+'-job.json'); primary(jp,job)
            out = R/phase
            lease = reserve(key,[dict(path=str(v),access=a) for v,a in [(data.parent,'read'),(out,'write')]],10*1024**3,q['per_phase_reserved_disk_bytes'])
            write(R/(phase+'-reservation.json'),lease)
            fingerprint = condition_record(R,phase,job,model,solo_rec)
            last=[0.]
            def monitor(state=None):
                if time.monotonic()-last[0] < 2: return
                last[0] = time.monotonic(); check()
                require(not out.exists() or _allocated_output_bytes(out) <= q['per_phase_output_bytes'],'phase_output_budget')
                pool.heartbeat(lease['token'],ttl_seconds=q['native_evaluation_wall_seconds']+600)
            try:
                result = run_job('physical-model-evaluate',jp,data,runtime,out,q['native_evaluation_wall_seconds'],
                    process_policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=8*1024**3,tasks=64,cooperative_capture=True),
                    job_source_transport=TRANSPORT,monitor=monitor)
                require(result['execution']=='completed' and result['validity']=='valid' and result['analysis']['frozen_model_verified'] and
                    len(result['analysis']['metrics']['trials'])==8 and file_record(data)==data_record and inspect(out/'process/contained')['all_processes_closed'], 'complete_frozen_evaluation_required')
                item = dict(phase=phase, counts=result['analysis']['metrics']['pooled_counts'], model_revision=model['model_revision'],
                    threshold=audit_physical_model_data(model,frozen=True)['effective_threshold'], native_execution=file_record(out/'native/execution.json'),
                    complete_windows=8,frozen_model_verified=True,run_manifest=file_record(out/'run-manifest.json'),condition_fingerprint=fingerprint)
                if phase=='baseline':
                    candidate = propose_physical_same_matrix_threshold(out/'native',job,model)
                    write(R/'threshold-proposal.json',candidate);item['proposal']=candidate
                write(R/(phase+'-result.json'),item);phases.append(item)
            finally:
                if not (out/'process/contained/request.json').exists() or inspect(out/'process/contained')['all_processes_closed']:
                    pool.release(lease['token'],note='Actual frozen eight-pattern evaluation group closed.');lease=None
        require(file_record(solo)==solo_rec,'source_model_changed')
        item=dict(profile_id=pid,original_training_outcome=case['training_outcome'],training_completed=case['completed_boundary'],diagnostic_evaluation=True,
            source_solo=solo_rec,phases=phases,same_matrix=True,independent_holdout=False,new_Train=False,training_certificate_transferred=False,scientific_verdict=None)
        write(R/'result.json',item);results.append(item)
    require(all(file_record(Path(p))==r for p,r in immutable.items()),'immutable_source_changed_after_science')
    require(_source_snapshot(A,q['actor_commit'])==snapshot and source_closure(sdk)==runtime_value['source_closure'],'source_after_check')
    report=write(O/'result.json',dict(cases=results,protocol='historical_same_matrix',independent_holdout=False,new_Train=False,
        original_training_status_retained=True,original_process_execution='timeout',original_runtime_provenance='incomplete_loaded_files',source_training_history_audited=False,training_certificate_transferred=False,scientific_verdict=None))
    write(O/'terminal.json',dict(execution='completed',result=report,profiles=len(results),new_Train=False,UTC=now()))
except BaseException as e:
    write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Train=False,no_automatic_native_retry=True,original_sources_retained=True,UTC=now()))
    raise
