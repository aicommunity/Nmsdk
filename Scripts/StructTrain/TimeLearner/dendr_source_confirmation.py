"""Finite 5520-window source confirmation with isolated concurrent readers.

Each gate runs in its own Python process because NativeGate's loader/output
environment is process-global. One controller owns the complete shared worker
and primary-volume reservation; child Native groups remain independently bound.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import traceback

BASE=Path('/home/user/dendr-timelearner2')
HOST=Path('/home/user/timelearner-refactor')
PRIMARY=Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
GIB=1024**3


def write(path,value):
    with Path(path).open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')


def case(specification,sdk,output):
    sys.dont_write_bytecode=True;sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
    from Scripts.StructTrain.TimeLearner.dendr_corpus import audit_source_gate
    stop=threading.Event()
    def cancel_watch():
        while not stop.wait(.2):
            cancel=output/'process/cancel.request'
            if (output.parent.parent/'cancel.request').exists() and cancel.parent.is_dir() and not cancel.exists():
                cancel.write_text('Source confirmation coordinator cancelled\n')
    thread=threading.Thread(target=cancel_watch,daemon=True);thread.start()
    try:
        result=run_native_gate(specification,output)
        if result['validity']!='valid' or result['assertion_status']!='passed':return 2
        independent=audit_source_gate(output);write(output/'independent-source-readback.json',independent)
        return 0
    finally:
        stop.set();thread.join(timeout=1)


def run(controls):
    controls=Path(controls).resolve(strict=True);q=json.loads((controls/'request.json').read_bytes())
    assert sys.platform=='linux' and controls.parent==BASE/'controls'
    assert q['kind']=='dendr_timelearner2_source_confirmation' and q['schema_version']==1
    assert q['job_id']==controls.name and q['unit']=='dendr-timelearner2-'+controls.name
    group=Path('/proc/self/cgroup').read_text().strip().split(':',2)[2]
    assert group.endswith('/'+q['unit']+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']
    sdk=Path(q['sdk']).resolve(strict=True);assert sdk.parent==BASE/'sdk'
    sys.dont_write_bytecode=True;sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.native_evidence import load,require
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    from Scripts.StructTrain.TimeLearner.dendr_closed_publication import publish_closed_tree
    context=ArchiveContext(PRIMARY,'dendr-timelearner2',q['archive_id'],q['storage_id'],'primary');context.checked()
    runtime_path=Path(q['runtime_manifest']).resolve(strict=True);runtime=load(runtime_path)
    require(runtime_path.parent.parent==BASE/'readbacks' and source_closure(sdk)==runtime['source_closure'],
            'source_confirmation_runtime_source')
    verify_runtime(runtime);before=source_closure(sdk)
    requests=Path(q['request_root']).resolve(strict=True)
    require(requests.parent==PRIMARY/'incoming','source_confirmation_request_scope')
    index_path=requests/'index.json';require(file_record(index_path)['sha256']==q['request_index_sha256'],
        'source_confirmation_index_changed')
    index=load(index_path)
    require(index['kind']=='dendr_timelearner2_source_confirmation_requests' and index['source_conditions']==20 and
        index['windows']==5520 and index['prior_historical_windows']==80,'source_confirmation_finite_matrix')
    require(type(q['concurrency']) is int and q['concurrency']==2 and q['concurrency']<=os.cpu_count()-1,
        'source_confirmation_parallelism')
    local=BASE/'readbacks'/q['job_id'];output=local/'source-primary';published=PRIMARY/'runs'/q['job_id']
    materialized=PRIMARY/'historical-input-cache'/q['job_id']
    package=materialized.with_name(materialized.name+'-package')
    require(not any(p.exists() for p in (local,published,materialized,package)),'source_confirmation_fresh_outputs')
    require(shutil.disk_usage(BASE).free>=24*GIB and shutil.disk_usage(PRIMARY).free>=80*GIB,
            'source_confirmation_initial_space')
    local.mkdir();write(local/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    host=Reservations.open_existing(HOST/'resource-reservations.sqlite3')
    volume=Reservations.open_existing(HOST/'resource-reservations-disk2tb.sqlite3')
    lease=disk=thread=None;stop=threading.Event();errors=[];attempts=[];processes={};rows=[]
    def guard():
        context.checked()
        require(shutil.disk_usage(BASE).free>=16*GIB and shutil.disk_usage(PRIMARY).free>=64*GIB,
                'source_confirmation_free_floor')
        require(_allocated_output_bytes(local)<=8*GIB,'source_confirmation_local_ceiling')
        require(sum(_allocated_output_bytes(p) for p in (published,materialized,package) if p.exists())<=16*GIB,
                'source_confirmation_primary_ceiling')
        if lease:host.heartbeat(lease['token'],ttl_seconds=25200)
        if disk:volume.heartbeat(disk['token'],ttl_seconds=25200)
    def monitor():
        while not stop.wait(10):
            try:guard()
            except BaseException as error:
                errors.append(str(error));write(local/'resource-limit.json',dict(error=str(error)))
                if not (output/'cancel.request').exists():(output/'cancel.request').write_text('Resource stop\n')
                return
    try:
        lease=host.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access=a) for p,a in
            [(controls,'read'),(sdk,'read'),(runtime_path.parent,'read'),(local,'write')]],ttl_seconds=25200,
            demands=dict(slots=1,memory_bytes=8*GIB,disk_bytes=8*GIB))
        disk=volume.reserve('dtl2-'+q['job_id'],[dict(path=str(requests),access='read'),
            *[dict(path=str(p),access='write') for p in (published,materialized,package)]],
            ttl_seconds=25200,demands=dict(disk_bytes=16*GIB))
        write(local/'reservations.json',dict(worker=lease,primary=disk))
        output.mkdir()
        for name in ['specifications','cases','intents','controllers']:(output/name).mkdir()
        pending=[]
        for case_id,ref in sorted(index['conditions'].items()):
            require(re.fullmatch(r'span(25|50|100|200|480)-f(2000|20000)-(reset_per_trial|continuous_model_time)-confirmation',case_id)
                and ref['path']==case_id+'.json','source_confirmation_case_id')
            path=requests/ref['path'];binding=file_record(path)
            require(binding['size']==ref['bytes'] and binding['sha256']==ref['sha256'],'source_confirmation_input_changed')
            request=load(path);frequency=request['frequency_hz'];windows=272 if frequency==2000 else 280
            require(frequency in (2000,20000) and request['id']==case_id and len(request['patterns'])==windows and
                request['stage']==('remaining_corpus' if frequency==2000 else 'full_corpus'),'source_confirmation_input_contract')
            spec=dict(kind='timelearner_native_test_gate',schema_version=6,runtime_manifest=str(runtime_path),source_root=str(sdk),
                expected_test_ids=['DendrSourceOnly.DeclaredFiniteWindows'],maximum_wall_seconds=7200,asan_options='',
                cooperative_runtime_capture=True,process_limits=dict(memory_bytes=2*GIB,tasks=64),artifact_directories={},
                data_inputs=[dict(name='dendr-source-request.json',path=str(path),bytes=binding['size'],sha256=binding['sha256'])])
            spec_path=output/'specifications'/(case_id+'.json');write(spec_path,spec)
            pending.append((case_id,spec_path,windows))
        thread=threading.Thread(target=monitor,daemon=True);thread.start()
        while pending or processes:
            guard()
            while pending and len(processes)<q['concurrency'] and not errors:
                case_id,spec_path,windows=pending.pop(0);destination=output/'cases'/case_id
                write(output/'intents'/(case_id+'.json'),dict(case_id=case_id,output=str(destination),
                    specification=file_record(spec_path),physical_window_limit=windows,neuron_instantiated=False))
                log=(output/'controllers'/(case_id+'.log')).open('xb')
                args=['/usr/bin/python3','-B',str(Path(__file__).resolve()),'case',str(spec_path),str(sdk),str(destination)]
                write(output/'controllers'/(case_id+'-command.json'),dict(arguments=args))
                process=subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT,
                    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',GIT_NO_LAZY_FETCH='1'))
                processes[case_id]=(process,log,destination,windows,time.monotonic());attempts.append(destination)
            for case_id,values in list(processes.items()):
                process,log,destination,windows,started=values
                code=process.poll()
                if code is None:continue
                log.close();del processes[case_id]
                row=dict(case_id=case_id,returncode=code,declared_windows=windows,wall_seconds=time.monotonic()-started,
                    outcome='verified' if code==0 and (destination/'independent-source-readback.json').is_file() else 'failed')
                rows.append(row);write(output/'controllers'/(case_id+'-result.json'),row)
                write(local/'progress.pending',dict(stage='source_confirmation',completed=len(rows),declared=20,
                    active=list(processes),failed=sum(r['outcome']=='failed' for r in rows)))
                os.replace(local/'progress.pending',local/'progress.json')
            if errors and not processes:break
            time.sleep(.2)
        require(source_closure(sdk)==before,'source_confirmation_sdk_changed');verify_runtime(runtime)
        result=dict(kind='dendr_timelearner2_source_confirmation_result',schema_version=1,
            execution='completed',validity='valid' if len(rows)==20 and all(r['outcome']=='verified' for r in rows) and not errors else 'incomplete',
            cases=rows,declared_conditions=20,declared_windows=5520,concurrency=q['concurrency'],
            prior_historical_verified_windows=80,scientific_source_window_total=5600,
            prior_instrumentation_failure_windows=5,global_technical_slots_consumed=1,
            neuron_instantiated=False,scientific_trains=0,monitor_errors=errors,scientific_verdict=None)
        write(output/'terminal.json',result)
        publication=publish_closed_tree({'source':output},local/'publication',published,materialized,context,
            maximum_files=50000,maximum_bytes=6*GIB)
        write(local/'terminal.json',dict(result,**publication,primary_materialized_source=str(materialized/'source'),
            replica_publication='pending'))
    except BaseException as error:
        write(local/'failure.json',dict(error=str(error),traceback=traceback.format_exc(),scientific_verdict=None));raise
    finally:
        stop.set()
        if thread:thread.join(timeout=30)
        if processes:
            if not (output/'cancel.request').exists():(output/'cancel.request').write_text('Coordinator finalization\n')
            for process,log,*_ in processes.values():
                try:process.wait(timeout=30)
                except subprocess.TimeoutExpired:pass
                log.close()
        closed=not any(p.poll() is None for p, *_ in processes.values());closures=[]
        for destination in attempts:
            directory=destination/'process/contained'
            if not (directory/'request.json').exists():continue
            try:
                state=inspect(directory);closed=closed and state['all_processes_closed'];closures.append(dict(output=str(destination),state=state))
            except BaseException as error:closed=False;closures.append(dict(output=str(destination),error=str(error)))
        write(local/'native-closures.json',dict(all_processes_closed=closed,cases=closures))
        if closed:
            if disk:volume.release(disk['token'],note='All source confirmation groups and readers closed')
            if lease:host.release(lease['token'],note='All source confirmation groups and readers closed')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);commands=parser.add_subparsers(dest='operation',required=True)
    parent=commands.add_parser('run');parent.add_argument('controls',type=Path)
    child=commands.add_parser('case');child.add_argument('specification',type=Path);child.add_argument('sdk',type=Path);child.add_argument('output',type=Path)
    args=parser.parse_args()
    if args.operation=='case':raise SystemExit(case(args.specification,args.sdk,args.output))
    run(args.controls)
