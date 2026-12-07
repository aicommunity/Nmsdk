"""Audit two closed cold cases under one real Windows host reservation.

The two children replay retained DATA only. No Console is launched, no model
is retuned, and a successful reader never promotes a stopped training outcome.
The host lock and aggregate Job Object cover the entire parallel cohort.
"""
from pathlib import Path
import ctypes
import datetime
import gc
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import traceback


def load(path):
    return json.loads(Path(path).read_bytes())


def require(value, reason):
    if not value:
        raise ValueError(reason)


def context(controls):
    controls = Path(controls).resolve(strict=True); q = load(controls/'request.json')
    fields = set(('kind schema_version job_id base actor actor_commit source_controls '
        'source_commit worker_sha256 python source_root_commit maximum_wall_seconds '
        'minimum_free_bytes maximum_output_bytes memory_bytes child_memory_bytes').split())
    require(type(q) is dict and set(q) == fields and
        q['kind'] == 'timelearner_windows_closed_pair_audit' and
        type(q['schema_version']) is int and q['schema_version'] == 1,
        'closed_pair_audit_request_schema')
    require(os.name == 'nt' and q['base'] == 'D:/Projects/TimeLearnerWorker' and
        re.fullmatch('[a-z][a-z0-9-]{1,89}',q['job_id']), 'closed_pair_audit_worker_scope')
    base = Path(q['base']); actor = Path(q['actor']); source_controls = Path(q['source_controls'])
    require(controls == base/'controls'/q['job_id'] and actor.is_relative_to(base) and
        source_controls.parent == base/'controls' and source_controls != controls and
        all(p.resolve(strict=True) == p and not p.is_symlink() and not p.is_junction()
            for p in (base,controls,actor,source_controls)), 'closed_pair_audit_owned_paths')
    for key in ('actor_commit','source_commit','source_root_commit'):
        require(type(q[key]) is str and re.fullmatch('[0-9a-f]{40}',q[key]),'closed_pair_audit_commit:'+key)
    require(re.fullmatch('[0-9a-f]{64}',q['worker_sha256']) and
        hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == q['worker_sha256'],
        'closed_pair_audit_worker_changed')
    for key in ('maximum_wall_seconds','minimum_free_bytes','maximum_output_bytes',
                'memory_bytes','child_memory_bytes'):
        require(type(q[key]) is int and q[key] > 0,'closed_pair_audit_integer_budget:'+key)
    require(q['maximum_wall_seconds'] <= 14400 and q['minimum_free_bytes'] >= 32*1024**3 and
        q['maximum_output_bytes'] <= 256*1024**2 and
        2*1024**3 <= q['child_memory_bytes'] <= q['memory_bytes'] <= 16*1024**3 and
        Path(q['python']).is_file() and Path(q['python']).name.lower() == 'python.exe',
        'closed_pair_audit_declared_limits')
    sys.path.insert(0,str(actor))
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
    return q,base,actor,source_controls,base/'jobs'/q['job_id'],file_record,write_json_record,_kernel


def _job(api, kernel, name, memory, processes):
    handle = api.create_job(None,name);api.check(handle)
    limits = api.Limits();limits.basic.flags = 0x2000 | 0x200 | 0x8 | 0x20
    limits.basic.processes = processes;limits.basic.priority = 0x4000
    limits.job_memory = memory
    api.check(api.set_job(handle,9,ctypes.byref(limits),ctypes.sizeof(limits)))
    api.check(api.assign(handle,kernel.GetCurrentProcess()))
    # Keep the handle alive until process exit. Closing a KILL_ON_JOB_CLOSE
    # handle here would terminate this process, which is itself a member.
    return handle


def child(controls, profile):
    q,B,A,C,O,record,writer,kernel_api = context(controls)
    require(profile in ('asymrm_c1nf','tau_h0_cquarter'),'closed_pair_audit_profile')
    api,k = kernel_api();job_handle = _job(api,k,'Local\\TimeLearnerAudit-'+q['job_id']+'-'+profile,
                                          q['child_memory_bytes'],16)
    P = O/profile;require(P.is_dir(),'closed_pair_audit_child_output_missing')
    def write(name,value):return writer(P/name,value,output_root=P)['file']
    try:
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
        from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
        N = B/'jobs'/C.name/profile/'train/native'
        job = load(N/'job.json');source = load(C/(profile+'-job.json'))
        ex = load(N/'execution.json');initial = load(N/'initial-state.json')
        require(job == source and job['sha256'] == ex['job_sha256'] and
            ex['sha256'] == digest({key:value for key,value in ex.items() if key != 'sha256'}) and
            initial['configuration_sha256'] == digest(job['configuration']) and
            initial['training_started'] is False and initial['dynamics_checkpoint'] is False,
            'closed_pair_audit_actual_cold_case_binding')
        require(job['configuration']['model']['branch'] is True and
            job['configuration']['model']['normalization'] == 'N0' and
            job['configuration']['model']['frequency_hz'] == 2000,
            'closed_pair_audit_actual_family')
        started = time.monotonic();audit = audit_execution('train',N,job)
        require(audit['training_outcome'] == ex['training_outcome'],
                'closed_pair_audit_outcome_changed')
        proof = write('full-primary-audit.json',audit)
        write('terminal.json',dict(execution='completed',profile=profile,audit=proof,
            native_execution=record(N/'execution.json'),source_job=record(N/'job.json'),
            source_outcome=ex['training_outcome'],completed_boundary=ex['completed_boundary'],
            wall_seconds=time.monotonic()-started,full_DATA_audit_passed=True,
            native_execution_reattested=False,classification_not_performed=True,scientific_verdict=None))
        gc.collect()
    except BaseException as error:
        write('failure.json',dict(reason=repr(error),traceback=traceback.format_exc(),
            original_primary_retained=True,new_Native_calls=0))
        raise


def run(controls):
    q,B,A,C,O,record,writer,kernel_api = context(controls)
    require(not O.exists(),'closed_pair_audit_fresh_output_required')
    log = (Path(controls)/'worker.log').open('x',encoding='utf-8',buffering=1)
    sys.stdout = log;sys.stderr = log
    import msvcrt
    from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import live,task
    from Scripts.StructTrain.TimeLearner.windows_closed_frequency_recognition import _group_closed
    from Scripts.StructTrain.TimeLearner.windows_cold_frequency_matrix import live_output_bytes
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
    api,k = kernel_api();job_handle = _job(api,k,'Local\\TimeLearnerAudit-'+q['job_id'],q['memory_bytes'],64)
    lock = None;children = [];streams = [];started = time.monotonic()
    def write(name,value):return writer(O/name,value,output_root=O)['file']
    try:
        require(shutil.disk_usage(B).free >= q['minimum_free_bytes']+q['maximum_output_bytes'],
                'closed_pair_audit_disk_admission')
        # MemAvailable includes existing applications. Leave an explicit OS reserve.
        memory = api.Memory();memory.length = ctypes.sizeof(memory)
        require(bool(api.memory_status(ctypes.byref(memory))) and
                memory.available_physical >= q['memory_bytes']+3*1024**3,
                'closed_pair_audit_RAM_admission')
        require(not live(api,k,load(C/'owner.json')) and task('TimeLearner-'+C.name)['instances'] == 0 and
            load(C/'terminal.json')['execution'] == 'completed','closed_pair_audit_source_controller_live')
        require(subprocess.check_output(['git','-C',str(C),'rev-parse','HEAD'],
            creationflags=subprocess.CREATE_NO_WINDOW,text=True).strip() == q['source_commit'],
            'closed_pair_audit_source_control_changed')
        subprocess.run(['git','-C',str(C),'diff','--quiet','HEAD','--'],check=True,
                       creationflags=subprocess.CREATE_NO_WINDOW,capture_output=True,timeout=60)
        for profile in ('asymrm_c1nf','tau_h0_cquarter'):
            P = B/'jobs'/C.name/profile/'train/process'
            require(_group_closed(api,k,load(P/'owned-process.json')),
                    'closed_pair_audit_original_Native_group_live')
            result = load(P.parent/'process-result.json')
            require(result['all_processes_closed'] and result.get('runtime_provenance') == 'loaded_files_captured',
                    'closed_pair_audit_original_capture_missing')
        lock_path = B/'locks/worker.lock';lock = lock_path.open('a+b');lock.seek(0)
        if lock_path.stat().st_size == 0:lock.write(b'0');lock.flush();lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        before = _source_snapshot(A,q['actor_commit']);O.mkdir()
        owner = dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess()))
        write('owner.json',owner)
        writer(Path(controls)/'owner.json',owner,output_root=Path(controls))
        write('admission.json',dict(memory_bytes=q['memory_bytes'],child_memory_bytes=q['child_memory_bytes'],
            host_lock=str(lock_path),parallel_children=2,source_control_commit=q['source_commit'],
            source_root_commit=q['source_root_commit'],Native_launched=False))
        for profile in ('asymrm_c1nf','tau_h0_cquarter'):
            P = O/profile;P.mkdir();stdout=(P/'stdout.log').open('xb');stderr=(P/'stderr.log').open('xb')
            streams.extend([stdout,stderr])
            child_process = subprocess.Popen([q['python'],'-B',str(Path(__file__).resolve()),
                '_case',str(Path(controls).resolve()),profile],cwd=A,stdin=subprocess.DEVNULL,
                stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW,close_fds=True)
            children.append((profile,child_process))
        while any(p.poll() is None for _,p in children):
            require(time.monotonic()-started < q['maximum_wall_seconds'] and
                not(Path(controls)/'cancel.request').exists(),'closed_pair_audit_timeout_or_cancel')
            require(shutil.disk_usage(B).free >= q['minimum_free_bytes'] and
                live_output_bytes(O) <= q['maximum_output_bytes'],'closed_pair_audit_output_bound')
            if any(p.poll() not in (None,0) for _,p in children):
                raise RuntimeError('closed_pair_audit_child_failed')
            time.sleep(.5)
        require(all(p.returncode == 0 for _,p in children),'closed_pair_audit_child_exit')
        cases = [load(O/profile/'terminal.json') for profile,_ in children]
        require(all(case['full_DATA_audit_passed'] for case in cases),'closed_pair_audit_incomplete')
        require(_source_snapshot(A,q['actor_commit']) == before,'closed_pair_audit_actor_changed')
        write('terminal.json',dict(execution='completed',cases=cases,parallel_children=2,
            all_analysis_children_closed=True,new_Native_calls=0,source_Train_outcomes_unchanged=True,
            primary_publication_pending=True,classification_not_performed=True,scientific_verdict=None))
    except BaseException as error:
        if O.exists():write('failure.json',dict(reason=repr(error),traceback=traceback.format_exc(),
            new_Native_calls=0,original_primary_retained=True))
        else:
            writer(Path(controls)/'failure.json',dict(reason=repr(error),traceback=traceback.format_exc(),
                Native_started=False),output_root=Path(controls))
        raise
    finally:
        for _,p in children:
            if p.poll() is None:p.terminate()
        for _,p in children:
            try:p.wait(timeout=10)
            except subprocess.TimeoutExpired:p.kill();p.wait(timeout=10)
        for stream in streams:stream.close()
        if lock is not None:
            try:lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)
            finally:lock.close()


if __name__ == '__main__':
    sys.dont_write_bytecode = True
    try:
        if len(sys.argv) == 1:
            run(Path(__file__).resolve().parent)
        elif len(sys.argv) == 4 and sys.argv[1] == '_case':
            child(Path(sys.argv[2]),sys.argv[3])
        else:
            raise SystemExit('usage: worker.py [_case CONTROLS PROFILE]')
    except BaseException as error:
        # pythonw has no inherited console. Retain even an early schema/import
        # failure next to this exact, owned worker; never overwrite a failure.
        if len(sys.argv) == 1:
            path = Path(__file__).resolve().parent/'startup-failure.json'
            with path.open('x',encoding='utf-8',newline='\n') as stream:
                json.dump(dict(reason=repr(error),traceback=traceback.format_exc(),
                    Native_started=False),stream,indent=2,allow_nan=False)
                stream.write('\n')
        raise
