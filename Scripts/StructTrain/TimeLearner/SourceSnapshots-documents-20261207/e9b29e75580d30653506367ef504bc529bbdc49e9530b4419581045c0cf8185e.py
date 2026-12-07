"""Measure Native throughput at 1/2/4/7 processes under one host admission.

These are technical replicas of one fixed eight-pattern evaluation. They are
not new independent scientific observations, training or threshold selection.
The parent holds the ordinary host lock and bounds the complete process tree;
inner backend locks only partition that already admitted, owned cohort.
"""
from pathlib import Path
import ctypes
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import traceback


def load(path):return json.loads(Path(path).read_bytes())
def require(value, reason):
    if not value:raise ValueError(reason)
def write(path, value):
    with Path(path).open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')
def record(path):
    path=Path(path);return dict(path=str(path),size=path.stat().st_size,
        sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def context(controls):
    C=Path(controls).resolve(strict=True);q=load(C/'request.json');B=Path(q['base']);A=Path(q['actor'])
    require(os.name=='nt' and B==Path('C:/Projects/TimeLearnerWorker') and C==B/'controls'/q['job_id']
        and A.is_relative_to(B) and A.resolve(strict=True)==A,
        'parallel_benchmark_owned_scope')
    require(q['kind']=='timelearner_windows_native_parallel_benchmark' and q['schema_version']==1
        and q['concurrency_levels']==[1,2,4,7] and q['memory_bytes']==10*1024**3
        and q['child_memory_bytes']==1024**3 and q['native_memory_bytes']==512*1024**2
        and q['maximum_output_bytes']==2*1024**3 and q['minimum_free_bytes']==32*1024**3
        and q['maximum_wall_seconds']==7200 and q['maximum_case_wall_seconds']==1200
        and record(Path(__file__))['sha256']==q['worker_sha256'],
        'parallel_benchmark_declared_limits')
    sys.path.insert(0,str(A))
    from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
    return q,B,A,C,B/'jobs'/q['job_id'],_kernel


def own_job(api,k,name,memory,processes):
    h=api.create_job(None,name);api.check(h);v=api.Limits()
    v.basic.flags=0x2000|0x200|0x8|0x20;v.basic.processes=processes;v.basic.priority=0x4000;v.job_memory=memory
    api.check(api.set_job(h,9,ctypes.byref(v),ctypes.sizeof(v)));api.check(api.assign(h,k.GetCurrentProcess()))
    return h


def case(controls,level,index):
    q,B,A,C,O,kernel_api=context(controls);api,k=kernel_api();P=O/('parallel-'+str(level))/str(index)
    require(level in q['concurrency_levels'] and 0<=index<level and P.is_dir(),'parallel_benchmark_case_scope')
    handle=own_job(api,k,'Local\\TimeLearnerBenchmark-'+q['job_id']+'-'+str(level)+'-'+str(index),q['child_memory_bytes'],16)
    try:
        from Scripts.StructTrain.TimeLearner.windows_process import execute
        from Scripts.StructTrain.TimeLearner.native_gate import _environment
        from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution,validate_job
        runtime=load(q['runtime']['path']);job=load(q['source_job']['path'])
        require(record(q['runtime']['path'])==q['runtime'] and record(q['source_job']['path'])==q['source_job'],
            'parallel_benchmark_input_changed')
        validate_job('physical-model-evaluate',job,(job['source_model_data'],))
        # Preserve the identical scientific job, including IDs, for exact byte
        # comparison. Attempt identity and all files/processes are separate.
        shutil.copyfile(q['source_job']['path'],P/'job.json')
        def guard(_):
            require(not(C/'cancel.request').exists() and shutil.disk_usage(B).free>=q['minimum_free_bytes'],
                'parallel_benchmark_cancel_or_disk_floor')
        with _environment({key:runtime['loader_environment'].get(key)for key in ['PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM']}):
            result=execute(runtime,['--app-ini',runtime['app_ini']['path'],'--timelearner-physical-model-evaluate',
                str(P/'job.json'),'--timelearner-output',str(P/'native')],Path(runtime['executable']['path']).parent,
                P/'process',memory_bytes=q['native_memory_bytes'],maximum_processes=16,
                maximum_wall_seconds=q['maximum_case_wall_seconds'],lock_file=O/('inner-'+str(level)+'-'+str(index)+'.lock'),
                cancel_file=C/'cancel.request',cooperative_capture=True,monitor=guard)
        write(P/'process-result.json',result)
        require(result['execution']=='completed' and result['all_processes_closed'] and
            result.get('runtime_provenance')=='loaded_files_captured','parallel_benchmark_Native_failed')
        audit=audit_execution('physical-model-evaluate',P/'native',job,(job['source_model_data'],))
        write(P/'audit.json',audit)
        names=['model.json','model-after.json','evaluation.json']+['trial-'+str(i)+'.json'for i in range(len(job['trials']))]
        hashes={n:record(P/'native'/n)['sha256']for n in names}
        write(P/'terminal.json',dict(execution='completed',waveforms_and_models=hashes,
            observed_Native_peak_bytes=load(P/'process/limits-after.json')['peak_job_memory_bytes'],
            Native_wall_seconds=result['wall_seconds'],metrics=audit['metrics'],
            frozen_model_verified=audit['frozen_model_verified'],new_training=False,technical_replica=True))
    except BaseException as e:
        write(P/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc()));raise


def run(controls):
    q,B,A,C,O,kernel_api=context(controls);require(not O.exists(),'parallel_benchmark_fresh_output_required')
    log=(C/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
    import msvcrt
    from Scripts.StructTrain.TimeLearner.windows_cold_frequency_matrix import live_output_bytes
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
    api,k=kernel_api();handle=own_job(api,k,'Local\\TimeLearnerBenchmark-'+q['job_id'],q['memory_bytes'],128)
    lock=None;children=[];streams=[];started=time.monotonic()
    try:
        require(record(q['runtime']['path'])==q['runtime'] and record(q['source_job']['path'])==q['source_job'],
            'parallel_benchmark_source_changed')
        memory=api.Memory();memory.length=ctypes.sizeof(memory);api.check(api.memory_status(ctypes.byref(memory)))
        require(memory.available_physical>=q['memory_bytes']+3*1024**3 and
            shutil.disk_usage(B).free>=q['minimum_free_bytes']+q['maximum_output_bytes'],'parallel_benchmark_admission')
        require(q['concurrency_levels'][-1]*q['child_memory_bytes']+1024**3<=q['memory_bytes'],
            'parallel_benchmark_aggregate_memory_allowance')
        lock_path=B/'locks/worker.lock';lock=lock_path.open('a+b');lock.seek(0)
        if lock_path.stat().st_size==0:lock.write(b'0');lock.flush();lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        before=_source_snapshot(A,q['actor_commit']);O.mkdir();owner=dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess()))
        write(C/'owner.json',owner);write(O/'owner.json',owner)
        write(O/'admission.json',dict(host_lock=str(lock_path),aggregate_job_limits=api.limits(handle),
            available_memory_bytes=memory.available_physical,source_root_commit=q['source_root_commit'],
            shared_immutable_runtime=True,separate_job_outputs=True,technical_replicas=True,
            training=False,calibration=False,new_scientific_cases=False))
        rows=[];baseline=None;previous_throughput=None
        for level in q['concurrency_levels']:
            phase=O/('parallel-'+str(level));phase.mkdir();batch_start=time.monotonic();children=[]
            for i in range(level):
                P=phase/str(i);P.mkdir();stdout=(P/'stdout.log').open('xb');stderr=(P/'stderr.log').open('xb');streams.extend([stdout,stderr])
                p=subprocess.Popen([q['python'],'-B',str(Path(__file__).resolve()),'_case',str(C),str(level),str(i)],
                    cwd=A,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,
                    creationflags=subprocess.CREATE_NO_WINDOW,close_fds=True)
                children.append(p)
            while any(p.poll()is None for p in children):
                require(time.monotonic()-started<q['maximum_wall_seconds'] and not(C/'cancel.request').exists(),
                    'parallel_benchmark_timeout_or_cancel')
                require(shutil.disk_usage(B).free>=q['minimum_free_bytes'] and live_output_bytes(O)<=q['maximum_output_bytes'],
                    'parallel_benchmark_output_bound')
                require(all(p.poll()in(None,0)for p in children),'parallel_benchmark_child_failed')
                time.sleep(1)
            require(all(p.returncode==0 for p in children),'parallel_benchmark_child_exit')
            duration=time.monotonic()-batch_start;cases=[load(phase/str(i)/'terminal.json')for i in range(level)]
            if baseline is None:baseline=cases[0]['waveforms_and_models']
            require(all(c['waveforms_and_models']==baseline for c in cases),'parallel_benchmark_response_changed')
            throughput=level/duration;ratio=None if previous_throughput is None else throughput/previous_throughput
            row=dict(concurrency=level,batch_wall_seconds=duration,cases_per_hour=throughput*3600,
                throughput_ratio_to_previous=ratio,all_waveforms_and_models_byte_equal=True,
                maximum_Native_peak_bytes=max(c['observed_Native_peak_bytes']for c in cases),
                aggregate_peak_bytes=api.limits(handle)['peak_job_memory_bytes'])
            rows.append(row);write(phase/'terminal.json',row)
            if previous_throughput is not None and ratio<1.05:break
            previous_throughput=throughput
        require(_source_snapshot(A,q['actor_commit'])==before,'parallel_benchmark_actor_changed')
        write(O/'terminal.json',dict(execution='completed',levels=rows,all_groups_closed=True,
            all_waveforms_and_models_byte_equal=True,technical_replicas=True,new_scientific_cases=False,
            recommended_measured_concurrency=max(rows,key=lambda x:x['cases_per_hour'])['concurrency'],
            scope='this fixed Ns physical evaluation only; not large training',scientific_verdict=None))
    except BaseException as e:
        write((O if O.is_dir()else C)/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc()));raise
    finally:
        for p in children:
            if p.poll()is None:p.terminate()
        for p in children:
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
        elif len(sys.argv)==5 and sys.argv[1]=='_case':case(Path(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]))
        else:raise SystemExit('usage: worker.py [_case CONTROLS CONCURRENCY INDEX]')
    except BaseException as e:
        if len(sys.argv)==1:
            write(Path(__file__).resolve().parent/'startup-failure.json',dict(reason=repr(e),traceback=traceback.format_exc()))
        raise
