"""Ten genuine M4 engineering controls under registered capture supervision."""
from __future__ import annotations
import argparse
import ctypes
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import sys
import time
import traceback


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--producer-root',required=True);a=p.parse_args()
    if os.name!='nt' or socket.gethostname().upper()!='AQUA3060':raise RuntimeError('capture_backend_group_server15')
    sys.dont_write_bytecode=True;source=Path(__file__).resolve().parents[3];sys.path[:0]=[str(source),str(Path(__file__).parent)]
    c=load('capture_backend_group_control',Path(__file__).parent/'Run-Server15CaptureBackendControl.py')
    os.environ['PATH']=str(c.GIT.parent)+os.pathsep+os.environ.get('PATH','')
    registration=c.registered_python(source,a.producer_root)
    from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory,prepare_tickets
    from Scripts.StructTrain.AxoneTimeLearner.windows_group_reservation import GroupReservation
    from Scripts.StructTrain.AxoneTimeLearner.windows_group_coordinator import GroupRun
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    seal=load('capture_backend_group_seal',Path(__file__).parent/'Seal-Server15Attempt.py');data,_,_=seal.root_identity(c.DATA,'7d37d9df-beda-4bdd-9cc2-7068e364f154')
    out=data/'Experiments/capture-backend-m4-group-191-01';registry=data/'GroupWorkers/capture-backend-m4-group-191-01'
    c.need(not out.exists() and not registry.exists(),'capture_backend_group_no_model_retry');out.mkdir()
    ids=['capture-backend-m4-parallel-191-p'+str(i).zfill(2)+'-01' for i in range(10)]
    contract=dict(kind='axone_registered_capture_group_contract',schema_version=1,producer_root=a.producer_root,
        compiled_root_commit=c.ROOT,backend_sha256=c.BACKEND,attempt_ids=ids,scientific_matrix_execution_authorized=False)
    contract_path=out/'contract.json';c.write(contract_path,contract)
    closure=source_closure(c.SDK);c.need(closure['root']['head']==c.ROOT,'capture_backend_group_sdk')
    transport=c.read(Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Runtime\2afbe214-01\transport.json'))
    template=Path(transport['source_runtime']);before=inventory(template);c.need(before==transport['files'],'capture_backend_group_runtime')
    c.need(shutil.disk_usage(data).free>=64*1024**3+10*256*1024**2,'capture_backend_group_disk')
    workers=[];specifications={}
    for i,attempt in enumerate(ids):
        runtime=data/'Runtime'/attempt;c.need(not runtime.exists() and not (data/'NativeChecks'/attempt).exists(),'capture_backend_group_existing_case')
        shutil.copytree(template,runtime);c.need(inventory(runtime)==before,'capture_backend_group_private_runtime')
        case='p'+str(i).zfill(2)
        workers.append(dict(case_id=case,python=str(Path(sys.executable).resolve()),entry=str((Path(__file__).parent/'Run-Server15CaptureBackendControl.py').resolve()),
            arguments=['--producer-root',a.producer_root,'--attempt-id',attempt,'--group-contract',str(contract_path),'--native-group-ticket','../native-'+str(i)+'.json'],
            memory_bytes=1280*1024**2,maximum_processes=8,maximum_wall_seconds=2400))
        specifications[case]=dict(source_root=str(c.SDK),source_root_commit=c.ROOT,data_root=str(data),archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
            runtime=str(runtime),protocol=str(c.SDK/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P5-local-m4-observer-control-v3.json'),
            test_id=c.TEST,output=str(data/'NativeChecks'/attempt),memory_bytes=1024**3,wall_seconds=1800)
    result=dict(kind='axone_capture_backend_group_execution',schema_version=1,analysis_complete=False,complete=False,
        producer_root=a.producer_root,compiled_root_commit=c.ROOT,all_owned_worker_jobs_closed=False,
        actual_parallel_trace_qualification_complete=False,scientific_matrix_execution_authorized=False,cases={})
    run=None;closed=None
    try:
        reservation=GroupReservation.create(registry,data/'Locks/native-worker.lock',disk_capacity_bytes=128*1024**2,
            memory_capacity_bytes=13*1024**3,coordinator_memory_bytes=512*1024**2,minimum_free_memory_bytes=2*1024**3,
            minimum_free_disk_bytes=64*1024**3,maximum_workers=10)
        samples=[]
        for _ in range(2):
            m=reservation.api.Memory();m.length=ctypes.sizeof(m);reservation.api.check(reservation.api.memory_status(ctypes.byref(m)))
            samples.append(dict(available_physical_bytes=int(m.available_physical),utc_unix=time.time()));time.sleep(1)
        c.write(out/'memory-before-start.json',samples)
        c.need((os.cpu_count() or 0)>=10 and all(s['available_physical_bytes']>=15*1024**3 for s in samples),'capture_backend_group_actual_capacity')
        with reservation:
            with GroupRun(reservation,workers,128*1024**2,before_workers=lambda r,m:prepare_tickets(r,m,specifications)) as run:
                deadline=time.monotonic()+300
                while not all((run.directory/('ready-'+w['case_id']+'.json')).exists() for w in run.manifest['workers']):
                    c.need(time.monotonic()<deadline,'capture_backend_group_barrier_timeout');run.poll()
                    c.need(not run.results,'capture_backend_group_worker_failed_before_release');time.sleep(.05)
                c.write(run.directory/'release.json',dict(group_id=run.manifest['group_id'],case_ids=[w['case_id'] for w in run.manifest['workers']]))
                closed=run.wait()
            result.update(group_id=run.manifest['group_id'],group_result=closed,registry_directory=str(registry),
                all_owned_worker_jobs_closed=closed['all_owned_worker_jobs_closed'])
        for attempt in ids:result['cases'][attempt]=c.read(data/'NativeChecks'/attempt/'result.json')
        c.need(closed['all_workers_completed'] and all(v['native_checks_passed'] is True for v in result['cases'].values()),
            'capture_backend_group_native_incomplete')
        c.need(source_closure(c.SDK)==closure and c.registered_python(source,a.producer_root)==registration and
            all(inventory(data/'Runtime'/attempt)==before for attempt in ids),'capture_backend_group_source_or_runtime_changed')
        result['complete']=True
    except Exception:
        result['error']=traceback.format_exc()
        if run is not None and run.finished:closed=run.result;result.update(group_id=run.manifest['group_id'],group_result=closed)
        if closed is not None:result['all_owned_worker_jobs_closed']=closed['all_owned_worker_jobs_closed']
    c.write(out/'result.json',result);print(json.dumps({k:v for k,v in result.items() if k not in ('cases','group_result')}))
    return 0 if result['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
