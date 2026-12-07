"""Finite balanced-order DATA study with one real aggregate host lease.

Each concurrent case has a bounded Python cgroup and one separately bounded
Native cgroup. Their summed maxima, not current RSS, determine admission.
Existing sequential jobs and registry metadata are never modified.
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import argparse
import datetime
import gc
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import traceback


def load(p):return json.loads(Path(p).read_bytes())
def require(value,reason):
    if not value:raise ValueError(reason)
def write(p,v):
    with Path(p).open('x',encoding='utf-8',newline='\n')as f:
        json.dump(v,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())


def aggregate_memory(concurrency, controller, worker, native):
    require(type(concurrency)is int and 1<=concurrency<=15,'parallel_orders_concurrency')
    require(all(type(v)is int and 256*1024**2<=v<=8*1024**3 for v in (controller,worker,native)),
        'parallel_orders_memory_limits')
    return controller+concurrency*(worker+native)


def declared_cadence(request):
    """Legacy requests retain short cadence; new studies declare it explicitly."""
    version=request['schema_version']
    require(type(version)is int and version in (1,2,3,4,5),'parallel_orders_request_schema')
    if version<3:
        require('cadence'not in request,'parallel_orders_legacy_cadence_override')
        return 'short'
    require(type(request.get('cadence'))is str and request['cadence']in ('short','long'),
        'parallel_orders_explicit_cadence_required')
    return request['cadence']


def execution_waves(case_ids,concurrency):
    """Complete the first pair before admitting the declared wider batch."""
    require(type(case_ids)is list and case_ids and len(set(case_ids))==len(case_ids) and
        all(type(case_id)is str and case_id for case_id in case_ids) and
        type(concurrency)is int and 1<=concurrency<=15,'parallel_orders_wave_declaration')
    first=min(2,concurrency,len(case_ids));waves=[(first,case_ids[:first])]
    if first<len(case_ids):waves.append((concurrency,case_ids[first:]))
    return waves


def verify_closed_limits(directory,observed,expected_memory):
    """Use the bound kernel readback even after systemd unloads a closed unit."""
    directory=Path(directory);request=load(directory/'request.json');limits=load(directory/'limits-readback.json')
    binding=observed['binding']
    require(observed['all_processes_closed'] and request['memory_bytes']==expected_memory and
        binding['request_sha256']==request['sha256'] and limits['unit']==binding['unit']==request['unit'] and
        limits['invocation_id']==binding['invocation_id'] and limits['control_group']==binding['control_group'] and
        limits['memory.max']==str(expected_memory) and limits['memory.swap.max']=='0' and
        limits['pids.max']==str(request['tasks']) and binding['initial_main_pid']in limits['initial_members'] and
        (observed.get('memory_max')==expected_memory or 'memory_max'not in observed and
            observed['reason']=='bound_unit_and_group_absent'),'parallel_orders_bound_kernel_limits_changed')


def verify_source_design_gate(q,old,gate_request,terminal,tests,gate):
    """A platform transition needs a completed, file-bound eight-trial control.

    This verifies its metadata and exact observation bytes. The coordinator
    additionally audits the complete baseline run manifest before any Native.
    Historical manifests and the predecessor's runtime are never rewritten.
    """
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    require(terminal['execution']=='completed' and file_record(gate/'tests.json')==terminal['tests'] and
        tests['testsRun']==tests['expected_tests'] and tests['testsRun']>=7 and
        tests['errors']==tests['failures']==tests['skipped']==0,
        'parallel_orders_complete_source_design_gate_required')
    if q['schema_version']<5:
        require('runtime_transition'not in q and old['runtime']==q['runtime'] and
            gate_request['kind']=='timelearner_parallel_orders_metadata_preflight' and
            gate_request['actor']==q['actor'] and gate_request['actor_commit']==q['actor_commit'] and
            gate_request['source_manifest']==q['source_manifest'] and gate_request['runtime']==q['runtime'] and
            terminal['skipped']==0,'parallel_orders_exact_source_design_gate_changed')
        return None
    transition=q['runtime_transition']
    require(type(transition)is dict and set(transition)=={'kind','schema_version','old_runtime','acceptance_terminal'} and
        transition['kind']=='verified_platform_baseline8' and type(transition['schema_version'])is int and
        transition['schema_version']==1 and transition['old_runtime']==old['runtime'] and
        transition['acceptance_terminal']==file_record(gate/'terminal.json'),
        'parallel_orders_runtime_transition_declaration')
    require(gate_request['kind']=='timelearner_platform_baseline_closed_postprocess_recovery' and
        gate_request['schema_version']==4 and gate_request['old_runtime']==old['runtime'] and
        gate_request['new_runtime']==q['runtime'] and gate_request['source_manifest']==q['source_manifest'] and
        gate_request['source_model']==q['model'] and gate_request['sdk_source']==q['sdk_source'] and
        gate_request['model_revision']==q['model_revision'] and gate_request['threshold']==q['threshold'] and
        tests['testsRun']==30 and terminal['validity']=='valid' and terminal['all_native_groups_closed']is True and
        terminal['all8_baseline_observations_identical']is True and terminal['new_Native_calls']==0 and
        terminal['original_failed_controller_not_relabelled']is True,
        'parallel_orders_runtime_transition_control')
    for ref in [old['runtime'],q['runtime'],terminal['runtime'],terminal['exact_eight_pattern_comparison'],
                gate_request['completed_manifest']]:
        require(file_record(Path(ref['path']))==ref,'parallel_orders_runtime_transition_file_changed')
    before=load(old['runtime']['path']);after=load(q['runtime']['path'])
    changed={'resolved_libraries','runtime_identity','runtime_fingerprint'}
    require({k:v for k,v in before.items()if k not in changed}==
        {k:v for k,v in after.items()if k not in changed} and
        before['resolved_libraries']!=after['resolved_libraries'] and
        load(terminal['runtime']['path'])==after,'parallel_orders_transition_requires_unchanged_project_runtime')
    comparison=load(terminal['exact_eight_pattern_comparison']['path'])
    require(comparison['all8_equal']is True and comparison['new_Native_calls']==0 and
        comparison['model_revision']==q['model_revision'] and comparison['threshold']==q['threshold'] and
        comparison['baseline_manifest']==gate_request['completed_manifest'] and len(comparison['files'])==8,
        'parallel_orders_runtime_transition_eight_observations')
    original=Path(q['source_manifest']['path']).parent/'native'
    current=Path(gate_request['completed_baseline'])/'native'
    for i,row in enumerate(comparison['files']):
        name='trial-'+str(i)+'.json'
        require(row['name']==name and row['equal_bytes']is True and
            row['original']==file_record(original/name) and row['current']==file_record(current/name) and
            row['original']['size']==row['current']['size'] and row['original']['sha256']==row['current']['sha256'],
            'parallel_orders_runtime_transition_observation_changed')
    return dict(acceptance_terminal=transition['acceptance_terminal'],old_runtime=old['runtime'],
        runtime=q['runtime'],baseline_manifest=gate_request['completed_manifest'],
        comparison=terminal['exact_eight_pattern_comparison'],universal_platform_equivalence=False)


def context(request):
    request=Path(request).resolve(strict=True);C=request.parent;q=load(request);B=Path(q['base']);A=Path(q['actor'])
    require(sys.platform=='linux' and B in (Path('/home/user/Nmsdk-experiments'),Path('/media/user/Data/TimeLearnerRefactor'),
        Path('/home/user/timelearner-refactor')) and B.resolve(strict=True)==B and C==B/'requests'/q['job_id']
        and A.is_relative_to(B) and q['unit']=='timelearner-'+q['job_id'],'parallel_orders_owned_scope')
    require(q['kind']=='timelearner_linux_parallel_frozen_orders' and type(q['schema_version'])is int and q['schema_version']in(1,2,3,4,5),
        'parallel_orders_request_schema')
    require((q['schema_version']==1 and 'completed_case_reuse'not in q)or
        (q['schema_version']in (2,3,4,5) and type(q.get('completed_case_reuse'))is dict),'parallel_orders_reuse_declaration')
    require((q['schema_version']<4 and 'model_branch'not in q)or
        (q['schema_version']>=4 and type(q.get('model_branch'))is bool),'parallel_orders_topology_declaration')
    require((q['schema_version']<5 and 'runtime_transition'not in q)or
        (q['schema_version']==5 and type(q.get('runtime_transition'))is dict),'parallel_orders_runtime_transition_schema')
    declared_cadence(q)
    aggregate_memory(q['concurrency'],q['controller_memory_bytes'],q['worker_memory_bytes'],q['native_memory_bytes'])
    for key in ['maximum_wait_seconds','maximum_campaign_seconds','native_wall_seconds','maximum_output_bytes',
                'maximum_case_output_bytes']:
        require(type(q[key])is int and q[key]>0,'parallel_orders_positive_limit:'+key)
    require(q['native_wall_seconds']<=36000 and q['maximum_campaign_seconds']<=172800 and
        q['maximum_wait_seconds']<=259200 and q['maximum_case_output_bytes']<=q['maximum_output_bytes']<=64*1024**3,
        'parallel_orders_declared_bounds')
    if q['schema_version']<4:
        require(type(q['minimum_free_bytes'])is int and q['minimum_free_bytes']>=32*1024**3,
            'parallel_orders_declared_bounds')
    sys.path.insert(0,str(A))
    from Scripts.StructTrain.TimeLearner.parallel_output_budget import ParallelOutputBudget
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    O=ParallelOutputBudget(q,B).output
    require(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'parallel_orders_worker_changed')
    return q,B,A,C,O


def closed_group(path):
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    return not(path/'request.json').exists() or inspect(path)['all_processes_closed']


def case(request,case_id):
    q,B,A,C,O=context(request);P=O/case_id;decl=load(C/'declared-cases.json');row=decl['cases'][case_id]
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job
    from Scripts.StructTrain.TimeLearner.frozen_physical_order_study import declare_job,condition
    from Scripts.StructTrain.TimeLearner.job_source_transport import TRANSPORT
    from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
    from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
    require(file_record(Path(decl['source_job']['path']))==decl['source_job'],'parallel_orders_case_source_changed')
    original=load(decl['source_job']['path']);runtime=load(q['runtime']['path'])
    job,design=declare_job(original,q['job_id']+'/'+case_id,**row['study'])
    require(job['sha256']==row['job_sha256'] and design==row['design'] and
        condition(job,design,runtime,threshold=q['threshold'])==row['condition'],'parallel_orders_case_declaration_changed')
    write(P/'job.json',job)
    def guard(_):
        from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
        from Scripts.StructTrain.TimeLearner.parallel_output_budget import ParallelOutputBudget
        budget=ParallelOutputBudget(q,B)
        require(not(C/'cancel.request').exists() and shutil.disk_usage(budget.parent).free>=budget.output_floor and
            _allocated_output_bytes(P)<=q['maximum_case_output_bytes'],'parallel_orders_case_guard')
    result=run_job('physical-model-evaluate',P/'job.json',Path(q['model']['path']),Path(q['runtime']['path']),
        P/'run',q['native_wall_seconds'],process_policy=dict(kind='timelearner_native_process_policy',schema_version=1,
            backend='bound_cgroup',memory_bytes=q['native_memory_bytes'],tasks=64,cooperative_capture=True),
        job_source_transport=TRANSPORT,monitor=guard)
    require(result['execution']=='completed' and result['validity']=='valid' and result['analysis']['frozen_model_verified']
        and closed_group(P/'run/process/contained'),'parallel_orders_case_incomplete')
    spec,observations=load_physical_model_data_evaluation(P/'run/native/evaluation.json');metrics=result['analysis']['metrics']
    require(len(observations)==8 and metrics['effective_threshold']==q['threshold'] and
        metrics['model_revision']==q['model_revision'],'parallel_orders_case_model_or_trial_set_changed')
    timing=summarize_trial_timing(spec,observations,metrics)
    require(observations[-1]['end']-observations[-1]['stimulus_times'][-1]>=2-1e-12,'parallel_orders_final_tail')
    write(P/'terminal.json',dict(execution='completed',validity='valid',case_id=case_id,design=design,
        counts=metrics['pooled_counts'],timing=timing,model_revision=q['model_revision'],threshold=q['threshold'],
        source_training_outcome=q['original_training_outcome'],condition_fingerprint=row['condition']['condition_fingerprint'],
        native_manifest=file_record(P/'run/run-manifest.json'),new_Train=False,new_threshold_selection=False,
        all_native_groups_closed=True,scientific_verdict=None))


def run(request):
    q,B,A,C,O=context(request);require(not O.exists(),'parallel_orders_fresh_output')
    from Scripts.StructTrain.TimeLearner.parallel_output_budget import ParallelOutputBudget
    outputs=ParallelOutputBudget(q,B);M=outputs.meta
    require(not M.exists(),'parallel_orders_fresh_metadata')
    group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
    require((group/'memory.max').read_text().strip()==str(q['controller_memory_bytes']) and
        (group/'memory.swap.max').read_text().strip()=='0','parallel_orders_controller_kernel_limit')
    from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,resolved_libraries,runtime_content_identity,digest_json
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError,coalesce_resource_requests
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.contained_runner import execute
    from Scripts.StructTrain.TimeLearner.contained_process import stop,inspect
    from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_run_manifest
    from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
    from Scripts.StructTrain.TimeLearner.frozen_physical_order_study import declare_job,condition
    M.mkdir();write(M/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
    log=(M/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
    before=_source_snapshot(A,q['actor_commit']);lease=None;pool=Reservations.open_existing(B/'resource-reservations.sqlite3')
    cancelled=threading.Event();guard_lock=threading.Lock();last=[0.];started=[None];attempted=[];results=[]
    total_memory=aggregate_memory(q['concurrency'],q['controller_memory_bytes'],q['worker_memory_bytes'],q['native_memory_bytes'])
    def progress(**v):
        p=M/'progress.pending.json';write(p,dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),calculation_output=str(O),**v));os.replace(p,M/'progress.json')
    def guard(_=None):
        require(not cancelled.is_set() and not(C/'cancel.request').exists(),'parallel_orders_cancelled')
        with guard_lock:
            if time.monotonic()-last[0]<2:return
            last[0]=time.monotonic()
            require(time.monotonic()-started[0]<q['maximum_campaign_seconds'],
                'parallel_orders_campaign_guard')
            outputs.guard()
            pool.heartbeat(lease['token'],ttl_seconds=1200)
            outputs.heartbeat()
    def execute_case(case_id,python_runtime):
        P=O/case_id
        try:
            require(not cancelled.is_set(),'parallel_orders_not_started_after_failure');P.mkdir()
            with guard_lock:attempted.append(P)
            r=execute(python_runtime,['-B',str(C/'worker.py'),str(request),'--case',case_id],A,P/'controller',
                q['native_wall_seconds']+1800,memory_bytes=q['worker_memory_bytes'],tasks=128,
                cancel_file=C/'cancel.request',monitor=guard)
            require(r['execution']=='completed' and r['all_processes_closed'] and (P/'terminal.json').is_file(),
                'parallel_orders_Python_case_failed:'+case_id)
            outer=inspect(P/'controller/contained');inner=inspect(P/'run/process/contained')
            native_request=load(P/'run/process/contained/request.json')
            require(native_request['controller']==dict(pid=outer['binding']['initial_main_pid'],
                start_ticks=outer['binding']['initial_start_ticks']),'parallel_orders_worker_Native_owner_changed')
            verify_closed_limits(P/'controller/contained',outer,q['worker_memory_bytes'])
            verify_closed_limits(P/'run/process/contained',inner,q['native_memory_bytes'])
            return load(P/'terminal.json')
        except BaseException:
            cancelled.set();raise
        finally:
            try:
                outer=P/'controller/contained'
                if(outer/'request.json').exists() and not closed_group(outer):stop(outer)
                require(closed_group(outer),'parallel_orders_Python_closure_unknown')
                inner=P/'run/process/contained'
                if(inner/'request.json').exists() and not closed_group(inner):stop(inner)
                require(closed_group(inner),'parallel_orders_Native_closure_unknown')
            except BaseException:
                cancelled.set();raise
    try:
        for key in ['runtime','source_manifest','model','source_catalogue','predecessor_request','predecessor_owner','design_gate_request']:
            require(file_record(Path(q[key]['path']))==q[key],'parallel_orders_input_changed:'+key)
        gate_request=load(q['design_gate_request']['path']);gate=B/'readbacks'/gate_request['job_id']
        require(q['schema_version']==5 or (gate_request['kind']=='timelearner_parallel_orders_metadata_preflight' and
            gate_request['actor']==q['actor'] and gate_request['actor_commit']==q['actor_commit'] and
            gate_request['source_manifest']==q['source_manifest'] and gate_request['runtime']==q['runtime']),
            'parallel_orders_exact_source_design_gate_changed')
        old=load(q['predecessor_request']['path']);previous=B/'readbacks'/old['job_id'];old_owner=load(q['predecessor_owner']['path'])
        require(old['kind']=='timelearner_frozen_cadence_campaign' and old['model']==q['model'] and
            (q['schema_version']==5 or old['runtime']==q['runtime']) and old['model_revision']==q['model_revision'] and old['threshold']==q['threshold'] and
            old['source_manifest']==q['source_manifest'] and old['source_catalogue']==q['source_catalogue'] and
            old['sdk_source']==q['sdk_source'] and old['original_training_outcome']==q['original_training_outcome'],
            'parallel_orders_exact_predecessor_changed')
        waiting=time.monotonic();transition_proof=None
        while True:
            require(not(C/'cancel.request').exists() and time.monotonic()-waiting<q['maximum_wait_seconds'],
                'parallel_orders_wait_budget_or_cancel')
            require(not(previous/'failure.json').exists(),'parallel_orders_predecessor_failed_no_automatic_replay')
            require(not(gate/'failure.json').exists(),'parallel_orders_source_design_gate_failed')
            if(previous/'terminal.json').is_file() and (gate/'terminal.json').is_file():
                gate_terminal=load(gate/'terminal.json');gate_tests=load(gate/'tests.json')
                transition_proof=verify_source_design_gate(q,old,gate_request,gate_terminal,gate_tests,gate)
                terminal=load(previous/'terminal.json')
                require(terminal['execution']=='completed' and terminal['validity']=='valid' and terminal['completed_cases']==32,
                    'parallel_orders_requires_completed_predecessor_32')
                state=dict(l.split('=',1)for l in subprocess.check_output(['systemctl','--user','show',q['predecessor_unit'],
                    '-p','MainPID','-p','InvocationID'],text=True).splitlines())
                require(state['InvocationID']in('',q['predecessor_invocation_id']),'parallel_orders_predecessor_unit_reused')
                try:
                    f=Path('/proc',str(old_owner['pid']),'stat').read_text().rsplit(') ',1)[1].split()
                    owner_live=f[19]==old_owner['start_ticks'] and f[0]not in('Z','X')
                except(FileNotFoundError,ProcessLookupError):owner_live=False
                if state['MainPID']=='0' and not owner_live and pool.inspect()['reserved']['slots']==0:break
            progress(phase='waiting-for-exact-predecessor-and-real-Main-lease');time.sleep(5)
        previous_results=list(previous.glob('*-result.json'));require(len(previous_results)==32,'parallel_orders_predecessor_set_incomplete')
        for p in previous_results:
            row=load(p);manifest=Path(row['native_manifest']['path'])
            require(file_record(manifest)==row['native_manifest'] and closed_group(manifest.parent/'process/contained'),
                'parallel_orders_predecessor_group_not_closed')
        mem=int(next(l.split()[1]for l in Path('/proc/meminfo').read_text().splitlines()if l.startswith('MemAvailable:')))*1024
        require(mem>=total_memory+3*1024**3,'parallel_orders_resource_admission')
        outputs.admit()
        physical={(p.read_text().strip(),(p.parent/'physical_package_id').read_text().strip())for p in Path('/sys/devices/system/cpu').glob('cpu[0-9]*/topology/core_id')}
        require(q['concurrency']<=max(1,len(physical)-1),'parallel_orders_physical_CPU_allowance')
        rt=load(q['runtime']['path'])
        catalogue=load(q['source_catalogue']['path'])
        require(catalogue.get('original_training_outcome',catalogue.get('source_training_outcome'))==
            q['original_training_outcome'],'parallel_orders_original_outcome_changed')
        resources=[(A,'read'),(C,'read'),(Path(q['sdk_source']),'read'),(Path(rt['executable']['path']).parent,'read'),
            (Path(q['source_manifest']['path']).parent,'read'),(Path(q['model']['path']).parent,'read'),(previous,'read'),(M,'write')]
        if not outputs.separate and O!=M:resources.append((O,'write'))
        demand=dict(slots=1,memory_bytes=total_memory,disk_bytes=outputs.main_disk_bytes)
        require(all(demand[k]<=pool.capacity[k]for k in demand),'parallel_orders_batch_exceeds_persisted_capacity')
        resources=coalesce_resource_requests([dict(path=str(p),access=a)for p,a in resources])
        while True:
            try:
                outputs.admit()
                lease=pool.reserve(q['job_id'],resources,ttl_seconds=1200,demands=demand)
                outputs.reserve_volume()
                break
            except ReservationError as error:
                if str(error)not in ('reservation_capacity_exhausted','reservation_resource_conflict'):raise
                if lease is not None:
                    pool.release(lease['token'],note='No case started; output volume admission unavailable.')
                    lease=None
                require(time.monotonic()-waiting<q['maximum_wait_seconds'] and not(C/'cancel.request').exists(),
                    'parallel_orders_admission_wait_budget')
                time.sleep(5)
        write(M/'reservation.json',dict(host=lease,output_volume=outputs.lease)if q['schema_version']>=4 else lease)
        if O!=M:O.mkdir()
        started[0]=time.monotonic()
        progress(phase='admitted-real-batch-lease',completed_cases=0)
        write(M/'accepted-source-design-gate.json',dict(terminal=file_record(gate/'terminal.json'),tests=file_record(gate/'tests.json'),
            Native_calls_in_gate=gate_tests.get('new_Native_calls',gate_tests.get('new_Native_calls_in_design_tests')),
            runtime_transition=transition_proof,scope='metadata declarations, real ledger and explicitly declared platform control'))
        if transition_proof is not None:
            baseline=Path(transition_proof['baseline_manifest']['path']);value=load(baseline)
            require(audit_run_manifest(baseline)['run_evidence_consistent'] and value['execution']=='completed' and
                value['validity']=='valid' and value['analysis']['frozen_model_verified'] and
                value['runtime_fingerprint']==load(q['runtime']['path'])['runtime_fingerprint'] and
                closed_group(baseline.parent/'process/contained'),'parallel_orders_transition_baseline_not_accepted')
        require(source_closure(Path(q['sdk_source']))==rt['source_closure'] and
            audit_run_manifest(Path(q['source_manifest']['path']))['run_evidence_consistent'],'parallel_orders_original_runtime_or_source_invalid')
        source=Path(q['source_manifest']['path']).parent/'native/job.json';original=load(source);model=original['source_model_data']
        require(load(q['model']['path'])==model and model['model_revision']==q['model_revision'] and
            audit_physical_model_data(model,frozen=True)['effective_threshold']==q['threshold'] and
            model['configuration']['model']['branch']is q.get('model_branch',True) and model['configuration']['model']['frequency_hz']==2000,
            'parallel_orders_source_model_changed')
        rows={}
        for policy in ['reset_per_trial','preserve_neuron_dynamics']:
            for i in range(8):
                case_id=('reset-'if policy=='reset_per_trial'else'preserve-')+str(i)
                study=dict(order_index=i,cadence=declared_cadence(q),reset_policy=policy)
                job,design=declare_job(original,q['job_id']+'/'+case_id,**study)
                rows[case_id]=dict(study=study,job_sha256=job['sha256'],design=design,
                    condition=condition(job,design,rt,threshold=q['threshold']))
                del job;gc.collect()
        require(len({x['condition']['condition_fingerprint']for x in rows.values()})==16,'parallel_orders_duplicate_conditions')
        declaration=dict(cases=rows,source_job=file_record(source),concurrency=q['concurrency'],
            aggregate_memory_bytes=total_memory,source_model_revision=q['model_revision'],threshold=q['threshold'],
            all_permutations_checked=False,higher_order_history_balanced=False,new_Train=False,new_threshold_selection=False)
        subprocess.run(['git','-C',str(C),'diff','--quiet','HEAD','--'],check=True,capture_output=True)
        write(C/'declared-cases.json',declaration);subprocess.run(['git','-C',str(C),'add','--','declared-cases.json'],check=True,capture_output=True)
        subprocess.run(['git','-C',str(C),'-c','user.name=TimeLearner','-c','user.email=timelearner@local','commit','-qm',
            'Declare all sixteen balanced conditions before first Native case'],check=True,capture_output=True)
        write(M/'declaration.json',declaration);del original,model;gc.collect()
        for case_id,reference in q.get('completed_case_reuse',{}).items():
            require(case_id in rows and type(reference)is dict and set(reference)=={'path','sha256','size'},
                'parallel_orders_reuse_case_schema')
            terminal=Path(reference['path']);P=terminal.parent
            require(P.parent!=O and P.parent.parent==B/'readbacks' and
                terminal.name in('terminal.json','postprocessing-recovered-terminal.json') and
                file_record(terminal)==reference,'parallel_orders_reuse_owned_terminal')
            row=load(terminal);manifest=Path(row['native_manifest']['path'])
            require(row['execution']=='completed' and row['validity']=='valid' and row['case_id']==case_id and
                row['model_revision']==q['model_revision'] and row['threshold']==q['threshold'] and
                row['condition_fingerprint']==rows[case_id]['condition']['condition_fingerprint'] and
                row['design']==rows[case_id]['design'] and row['source_training_outcome']==q['original_training_outcome'] and
                manifest.parent==P/'run' and manifest.name in('run-manifest.json','postprocessing-recovered-run-manifest.json') and
                file_record(manifest)==row['native_manifest'],
                'parallel_orders_reuse_condition_or_model_changed')
            outer=inspect(P/'controller/contained');inner=inspect(P/'run/process/contained')
            verify_closed_limits(P/'controller/contained',outer,q['worker_memory_bytes'])
            verify_closed_limits(P/'run/process/contained',inner,q['native_memory_bytes'])
            native_request=load(P/'run/process/contained/request.json')
            require(native_request['controller']==dict(pid=outer['binding']['initial_main_pid'],
                start_ticks=outer['binding']['initial_start_ticks']),'parallel_orders_reuse_controller_changed')
            r=load(P/'controller/result.json');m=load(manifest)
            if r['execution']!='completed':
                recovery_reference=row['controller_postprocessing_recovery'];proof_path=Path(recovery_reference['path'])
                require(file_record(proof_path)==recovery_reference,'parallel_orders_reuse_recovery_proof_changed')
                proof=load(proof_path)
                require(r['execution']=='process_error' and r['reason']=='parallel_orders_cancelled' and
                    proof['kind']=='timelearner_closed_Native_postprocessing_recovery' and proof['schema_version']==1 and
                    proof['original_case_directory']==str(P) and proof['original_controller_result']==file_record(P/'controller/result.json') and
                    proof['completed_native_result']==file_record(P/'run/process/result.json') and
                    proof['recovered_manifest']==row['native_manifest'] and proof['original_files_unchanged']is True and
                    proof['original_failed_controller_not_relabelled']is True and proof['new_Native_calls']==0,
                    'parallel_orders_reuse_completed_Native_recovery_required')
            require(r['all_processes_closed'] and m['execution']=='completed' and
                m['validity']=='valid' and m['analysis']['frozen_model_verified'] and
                m['runtime_fingerprint']==rt['runtime_fingerprint'] and
                condition(load(P/'job.json'),row['design'],rt,threshold=q['threshold'])==rows[case_id]['condition'] and
                audit_run_manifest(manifest)['run_evidence_consistent'] and
                {k:m['analysis']['metrics']['pooled_counts'][k]for k in ['TP','FP','FN','TN']}==
                {k:row['counts'][k]for k in ['TP','FP','FN','TN']},'parallel_orders_reuse_execution_or_metrics_changed')
            recovered={**row,'reused_completed_case':reference,'new_Native_call_for_this_case':False}
            write(M/(case_id+'-result.json'),recovered);results.append(recovered)
        progress(phase='declared-and-recovered-completed-cases',completed_cases=len(results),declared_cases=len(rows))
        py=dict(schema_version=2,source_closure=dict(kind='timelearner_frozen_order_case_controller',actor=q['actor_commit'],
            worker_sha256=q['worker_sha256'],source_root_commit=q['source_root_commit']),executable=file_record(Path(sys.executable)),
            app_ini=file_record(Path(request)),compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),
            loaded_process_files=None,loader_environment={k:os.environ[k]for k in ['LD_LIBRARY_PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM']if k in os.environ},
            build_flags=dict(role='bounded Python controller; no compiled-neural-runtime claim'))
        py['runtime_identity']=runtime_content_identity(py);py['runtime_fingerprint']=digest_json(py['runtime_identity'])
        write(O/'case-controller-runtime.json',py)
        remaining=[case_id for case_id in rows if case_id not in q.get('completed_case_reuse',{})]
        for parallel_limit,selected in execution_waves(remaining,q['concurrency'])if remaining else []:
            progress(phase='starting-declared-parallel-wave',completed_cases=len(results),parallel_limit=parallel_limit)
            with ThreadPoolExecutor(parallel_limit)as executor:
                futures={executor.submit(execute_case,case_id,py):case_id for case_id in selected}
                for future in as_completed(futures):
                    row=future.result();results.append(row)
                    write(M/(row['case_id']+'-result.json'),row)
                    progress(phase='parallel-frozen-balanced-orders',completed_cases=len(results),parallel_limit=parallel_limit)
        require(len(results)==16 and _source_snapshot(A,q['actor_commit'])==before and
            all(file_record(Path(q[key]['path']))==q[key]for key in ['runtime','source_manifest','model','source_catalogue']),
            'parallel_orders_final_context_changed')
        write(M/'terminal.json',dict(execution='completed',validity='valid',completed_cases=16,observations=128,
            cases=sorted(results,key=lambda x:x['case_id']),aggregate_memory_bytes=total_memory,concurrency=q['concurrency'],
            original_training_outcome=q['original_training_outcome'],new_Train=False,new_threshold_selection=False,
            all_permutations_checked=False,higher_order_history_balanced=False,
            reused_completed_cases=len(q.get('completed_case_reuse',{})),new_Native_cases=len(remaining),
            calculation_output=str(O),separate_output_disk_lease=outputs.separate,
            full_primary_archive_and_independent_reader_and_figures_pending=True,scientific_verdict=None))
    except BaseException as e:
        cancelled.set();write(M/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),
            completed_cases=[r['case_id']for r in results],no_automatic_Native_retry=True));raise
    finally:
        if lease is not None and all(closed_group(p/'controller/contained')and closed_group(p/'run/process/contained')for p in attempted):
            outputs.release()
            pool.release(lease['token'],note='All admitted parallel Python and Native groups closed; files retained.')


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('request',type=Path);parser.add_argument('--case')
    args=parser.parse_args(argv)
    return case(args.request,args.case)if args.case is not None else run(args.request)


if __name__=='__main__':
    sys.dont_write_bytecode=True
    main()
