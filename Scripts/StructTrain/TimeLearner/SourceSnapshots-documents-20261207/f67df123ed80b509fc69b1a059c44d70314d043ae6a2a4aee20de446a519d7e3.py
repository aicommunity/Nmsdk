"""Finite scientific32-case Windows cadence cohort, two cases then up to seven.

One ordinary host lock and one aggregate Job Object cover every child. Model,
threshold and source outcome stay fixed; each case uses the production Native
backend and auditor. These are new protocol conditions, never new training.
"""
from pathlib import Path
import ctypes
import gc
import json
import os
import shutil
import subprocess
import sys
import time
import traceback


def load(p):return json.loads(Path(p).read_bytes())
def require(value,reason):
    if not value:raise ValueError(reason)
def write(p,v):
    with Path(p).open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')


def declared_limits(q):
    """Keep v1 unchanged; v2 accounts for complete nested child Job Objects."""
    version=q.get('schema_version')
    require(type(version)is int and version in (1,2),'parallel_cadence_request_schema')
    keys=['concurrency','memory_bytes','child_memory_bytes','native_memory_bytes',
        'maximum_output_bytes','minimum_free_bytes','maximum_wall_seconds','native_wall_seconds']
    require(all(type(q.get(key))is int for key in keys),'parallel_cadence_integer_limits')
    require(q['child_memory_bytes']==2560*1024**2 and q['native_memory_bytes']==1024**3 and
        q['maximum_output_bytes']==24*1024**3 and q['minimum_free_bytes']==32*1024**3 and
        q['maximum_wall_seconds']==82800 and q['native_wall_seconds']==7200,
        'parallel_cadence_declared_limits')
    if version==1:
        require(q['concurrency']==4 and q['memory_bytes']==14*1024**3,
            'parallel_cadence_legacy_limits_changed')
    else:
        # Native is a member of its child's Job Object, not a sibling cgroup.
        # Charge that entire child once; preserve two GiB for the coordinator.
        require(2<=q['concurrency']<=7 and q['memory_bytes']==
            2*1024**3+q['concurrency']*q['child_memory_bytes'],
            'parallel_cadence_aggregate_limits')


def admit_resources(q,available_memory,free_disk,physical_cores=None):
    declared_limits(q)
    require(type(available_memory)is int and type(free_disk)is int and
        available_memory>=q['memory_bytes']+3*1024**3 and
        free_disk>=q['minimum_free_bytes']+q['maximum_output_bytes'],
        'parallel_cadence_admission')
    if q['schema_version']==2:
        require(type(physical_cores)is int and physical_cores>0 and
            q['concurrency']<=max(1,physical_cores-1),'parallel_cadence_physical_CPU_allowance')


def physical_cpu_count():
    result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',
        '(Get-CimInstance Win32_Processor | Measure-Object -Property NumberOfCores -Sum).Sum'],
        capture_output=True,text=True,timeout=20,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    count=int(result.stdout.strip());require(count>0,'parallel_cadence_CPU_inventory_failed')
    return count


def context(C):
    C=Path(C).resolve(strict=True);q=load(C/'request.json');B=Path(q['base']);A=Path(q['actor']);O=B/'jobs'/q['job_id']
    declared_limits(q)
    allowed=(Path('D:/Projects/TimeLearnerWorker'),)if q['schema_version']==1 else (
        Path('D:/Projects/TimeLearnerWorker'),Path('C:/Projects/TimeLearnerWorker'))
    require(os.name=='nt' and B in allowed and C==B/'controls'/q['job_id'] and
        A.is_relative_to(B) and q['kind']=='timelearner_windows_parallel_frozen_cadence',
        'parallel_cadence_owned_scope')
    sys.path.insert(0,str(A))
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
    def record(p):return file_record(Path(p))
    require(record(C/'worker.py')['sha256']==q['worker_sha256'],'parallel_cadence_worker_changed')
    return q,B,A,O,record,_kernel


def own_job(api,k,name,memory,processes):
    handle=api.create_job(None,name);api.check(handle);v=api.Limits();v.basic.flags=0x2000|0x200|0x8|0x20
    v.basic.priority=0x4000;v.basic.processes=processes;v.job_memory=memory
    api.check(api.set_job(handle,9,ctypes.byref(v),ctypes.sizeof(v)));api.check(api.assign(handle,k.GetCurrentProcess()))
    actual=api.limits(handle)
    require(actual['flags']==v.basic.flags and actual['memory_bytes']==memory and
        actual['maximum_processes']==processes,'parallel_cadence_kernel_limits_not_applied')
    return handle


def case(C,phase):
    q,B,A,O,record,kernel_api=context(C);C=Path(C);P=O/phase;require(P.is_dir(),'parallel_cadence_case_scope')
    api,k=kernel_api();handle=own_job(api,k,'Local\\TimeLearnerCadence-'+q['job_id']+'-'+phase,q['child_memory_bytes'],32)
    try:
        from Scripts.StructTrain.TimeLearner.windows_process import execute
        from Scripts.StructTrain.TimeLearner.native_gate import _environment
        from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
        from Scripts.StructTrain.TimeLearner.frozen_physical_iti_study import declare_job,condition
        from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
        from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
        require(record(q['runtime']['path'])==q['runtime'] and record(q['source_job']['path'])==q['source_job'],
            'parallel_cadence_case_input_changed')
        rt=load(q['runtime']['path']);source=load(q['source_job']['path']);decl=load(O/'declared-controls/conditions.json')['cases'][phase]
        job,design=declare_job(source,q['job_id']+'/'+phase,**decl['study'])
        require(job['sha256']==decl['job_sha256'] and design==decl['design'] and
            condition(job,design,rt,threshold=q['threshold'])==decl['condition'],'parallel_cadence_case_declaration_changed')
        write(P/'job.json',job)
        def guard(_):require(not(C/'cancel.request').exists() and shutil.disk_usage(B).free>=q['minimum_free_bytes'],
            'parallel_cadence_case_cancel_or_disk_floor')
        with _environment({key:rt['loader_environment'].get(key)for key in ['PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM']}):
            result=execute(rt,['--app-ini',rt['app_ini']['path'],'--timelearner-physical-model-evaluate',str(P/'job.json'),
                '--timelearner-output',str(P/'native')],Path(rt['executable']['path']).parent,P/'process',
                memory_bytes=q['native_memory_bytes'],maximum_processes=16,maximum_wall_seconds=q['native_wall_seconds'],
                lock_file=O/('inner-'+phase+'.lock'),cancel_file=C/'cancel.request',cooperative_capture=True,monitor=guard)
        write(P/'process-result.json',result)
        require(result['execution']=='completed' and result['all_processes_closed'] and
            result.get('runtime_provenance')=='loaded_files_captured','parallel_cadence_Native_failed')
        analysis=audit_execution('physical-model-evaluate',P/'native',job,(job['source_model_data'],));write(P/'audit.json',analysis)
        metrics=analysis['metrics'];spec,observations=load_physical_model_data_evaluation(P/'native/evaluation.json')
        require(analysis['frozen_model_verified'] and len(observations)==8 and metrics['effective_threshold']==q['threshold'] and
            metrics['model_revision']==q['model_revision'] and observations[-1]['end']-observations[-1]['stimulus_times'][-1]>=2-1e-12,
            'parallel_cadence_frozen_model_or_window_changed')
        # This peak includes Python, its postprocessing and the nested Native.
        # Native's own peak alone is insufficient to size the next cohort.
        write(P/'child-limits-after-audit.json',dict(actual=api.limits(handle),
            identity=api.identity(k.GetCurrentProcess()),phase=phase,scope='whole_child_including_Native_and_audit'))
        write(P/'terminal.json',dict(execution='completed',validity='valid',phase=phase,design=design,counts=metrics['pooled_counts'],
            timing=summarize_trial_timing(spec,observations,metrics),source_training_outcome=q['original_training_outcome'],
            model_revision=q['model_revision'],threshold=q['threshold'],condition_fingerprint=decl['condition']['condition_fingerprint'],
            Native_peak_bytes=load(P/'process/limits-after.json')['peak_job_memory_bytes'],Native_wall_seconds=result['wall_seconds'],
            child_limits=record(P/'child-limits-after-audit.json'),
            native_execution=record(P/'native/execution.json'),audit=record(P/'audit.json'),process_result=record(P/'process-result.json'),
            new_Train=False,new_threshold_selection=False,all_Native_groups_closed=True,scientific_verdict=None))
    except BaseException as e:write(P/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc()));raise


def run(C):
    q,B,A,O,record,kernel_api=context(C);C=Path(C);require(not O.exists(),'parallel_cadence_fresh_output')
    log=(C/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.TimeLearner.windows_cold_frequency_matrix import live_output_bytes
    from Scripts.StructTrain.TimeLearner.frozen_physical_iti_study import declare_job,condition
    from Scripts.StructTrain.TimeLearner.linux_frozen_physical_followups import CADENCE_PHASES
    import msvcrt
    api,k=kernel_api();handle=own_job(api,k,'Local\\TimeLearnerCadence-'+q['job_id'],q['memory_bytes'],256)
    lock=None;children=[];streams=[];started=time.monotonic()
    try:
        memory=api.Memory();memory.length=ctypes.sizeof(memory);api.check(api.memory_status(ctypes.byref(memory)))
        cores=physical_cpu_count()if q['schema_version']==2 else None
        admit_resources(q,memory.available_physical,shutil.disk_usage(B).free,cores)
        path=B/'locks/worker.lock';lock=path.open('a+b');lock.seek(0)
        if path.stat().st_size==0:lock.write(b'0');lock.flush();lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        before=_source_snapshot(A,q['actor_commit']);O.mkdir();owner=dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess()))
        write(C/'owner.json',owner);write(O/'owner.json',owner)
        for key in ['runtime','source_job','source_terminal']:require(record(q[key]['path'])==q[key],'parallel_cadence_source_changed:'+key)
        prior=load(q['source_terminal']['path']);require(prior['execution']=='completed' and prior['validity']=='valid' and
            prior['frozen_model_verified'] and prior['native_groups_closed'] and prior['model_revision']==q['model_revision'] and
            prior['effective_threshold']==q['threshold'],'parallel_cadence_actual_frozen_source_required')
        rt=load(q['runtime']['path']);require(source_closure(Path(rt['windows_source_root']))==rt['source_closure'],
            'parallel_cadence_native_SDK_changed')
        original=load(q['source_job']['path']);rows={}
        for phase in CADENCE_PHASES:
            cadence,rotation,policy=phase.split('-');study=dict(rotation=int(rotation[1:]),cadence=cadence,
                reset_policy='reset_per_trial'if policy=='reset'else'preserve_neuron_dynamics')
            job,design=declare_job(original,q['job_id']+'/'+phase,**study)
            rows[phase]=dict(study=study,job_sha256=job['sha256'],design=design,
                condition=condition(job,design,rt,threshold=q['threshold']));del job;gc.collect()
        require(len(rows)==len({r['condition']['condition_fingerprint']for r in rows.values()})==32,'parallel_cadence_exact32_unique')
        F=O/'declared-controls';F.mkdir();(F/'.gitattributes').write_bytes(b'* -text\n')
        write(F/'conditions.json',dict(cases=rows,new_Train=False,new_threshold_selection=False,concurrency=q['concurrency']))
        shutil.copyfile(C/'request.json',F/'request.json')
        for args in [('init','-b','codex/declared-cadence'),('-c','user.name=TimeLearner','-c','user.email=timelearner@local','add','.'),
                     ('-c','user.name=TimeLearner','-c','user.email=timelearner@local','commit','-qm','Declare all32 scientific conditions before first Native')]:
            subprocess.run(['git','-C',str(F),*args],check=True,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
        write(O/'admission.json',dict(actual_aggregate_job_limits=api.limits(handle),host_lock=str(path),source_root_commit=q['source_root_commit'],
            physical_cores=cores,available_memory_bytes=memory.available_physical,
            aggregate_includes_all_nested_children=True,
            all32_declared_before_Native=True,all_permutations_checked=False,predecessors_balanced=False))
        def progress(**fields):
            p=C/'progress.pending.json';write(p,dict(wall_seconds=time.monotonic()-started,**fields));os.replace(p,C/'progress.json')
        results=[]
        for selected,limit in [(list(rows)[:2],2),(list(rows)[2:],q['concurrency'])]:
            pending=list(selected);children=[];progress(phase='frozen-cadence',completed_cases=len(results),parallel_limit=limit)
            while pending or children:
                require(time.monotonic()-started<q['maximum_wall_seconds'] and not(C/'cancel.request').exists() and
                    shutil.disk_usage(B).free>=q['minimum_free_bytes'] and live_output_bytes(O)<=q['maximum_output_bytes'],
                    'parallel_cadence_whole_guard')
                while pending and len(children)<limit:
                    phase=pending.pop(0);P=O/phase;P.mkdir();stdout=(P/'stdout.log').open('xb');stderr=(P/'stderr.log').open('xb');streams.extend([stdout,stderr])
                    p=subprocess.Popen([q['python'],'-B',str(Path(__file__).resolve()),'_case',str(C),phase],cwd=A,
                        stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW,close_fds=True)
                    children.append((p,phase))
                for p,phase in list(children):
                    if p.poll()is None:continue
                    require(p.returncode==0 and(O/phase/'terminal.json').is_file(),'parallel_cadence_child_failed:'+phase)
                    row=load(O/phase/'terminal.json');limits=load(O/phase/'child-limits-after-audit.json')['actual']
                    require(record(O/phase/'child-limits-after-audit.json')==row['child_limits'] and
                        limits['memory_bytes']==q['child_memory_bytes'] and limits['maximum_processes']==32 and
                        0<limits['peak_job_memory_bytes']<=q['child_memory_bytes'],
                        'parallel_cadence_child_limits_or_peak_changed')
                    results.append(row);write(O/(phase+'-result.json'),row);children.remove((p,phase))
                    progress(phase='frozen-cadence',completed_cases=len(results),parallel_limit=limit)
                time.sleep(1)
        require(len(results)==32 and _source_snapshot(A,q['actor_commit'])==before,'parallel_cadence_complete_or_actor_changed')
        for key in ['runtime','source_job','source_terminal']:require(record(q[key]['path'])==q[key],'parallel_cadence_final_input_changed')
        write(O/'terminal.json',dict(execution='completed',validity='valid',completed_cases=32,observations=256,cases=results,
            aggregate_job_limits_after_audit=api.limits(handle),concurrency=q['concurrency'],
            model_revision=q['model_revision'],threshold=q['threshold'],original_training_outcome=q['original_training_outcome'],
            all_Native_groups_closed=True,new_Train=False,new_threshold_selection=False,all_permutations_checked=False,
            full_primary_archive_and_independent_reader_and_figures_pending=True,scientific_verdict=None))
    except BaseException as e:write((O if O.is_dir()else C)/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc()));raise
    finally:
        for p,_ in children:
            if p.poll()is None:p.terminate()
        for p,_ in children:
            try:p.wait(timeout=10)
            except subprocess.TimeoutExpired:p.kill();p.wait(timeout=10)
        for stream in streams:stream.close()
        if lock is not None:
            try:lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)
            finally:lock.close()


if __name__=='__main__':
    sys.dont_write_bytecode=True
    try:
        if len(sys.argv)==1:run(Path(__file__).resolve().parent)
        elif len(sys.argv)==4 and sys.argv[1]=='_case':case(Path(sys.argv[2]),sys.argv[3])
        else:raise SystemExit('usage: worker.py [_case CONTROLS PHASE]')
    except BaseException as e:
        if len(sys.argv)==1:
            write(Path(__file__).resolve().parent/'startup-failure.json',dict(reason=repr(e),traceback=traceback.format_exc()))
        raise
