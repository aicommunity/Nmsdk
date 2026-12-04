"""Own two finite payload-only readers; never retry the original native model."""
from __future__ import annotations
import argparse
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import socket
import sys
import time
import uuid

DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\11b4de07')
CTL=Path(r'C:\Projects\nmsdk-axone-control')
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
GIB=1024**3


def need(value,reason):
    if not value: raise RuntimeError(reason)


def read(path): return json.loads(Path(path).read_bytes())
def write(path,value):
    with Path(path).open('x',encoding='utf-8') as stream: json.dump(value,stream,indent=2);stream.write('\n')
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module);return module


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--plan',type=Path,required=True)
    p.add_argument('--producer-root',required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--analysis-number',type=int,default=1);a=p.parse_args()
    need(1<=a.analysis_number<=99,'capture_failed_dispatch_analysis_number')
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','capture_failed_dispatch_server15')
    sys.dont_write_bytecode=True;sys.path[:0]=[str(SDK),str(SDK/SCRIPTS)]
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity,record
    from Scripts.StructTrain.AxoneTimeLearner.run_main_matrix_case import tree_bytes
    own=Path(__file__).parent
    reader=load('capture_failed_reader_declaration',own/'Analyze-Server15CaptureFailedTraining.py')
    seal=load('capture_failed_auxiliary_sealer',own/'Seal-Server15Attempt.py')
    data,marker,_=seal.root_identity(DATA,ARCHIVE);plan_path=a.plan.resolve(strict=True);before=record(plan_path);plan=read(plan_path)
    need(plan['kind']=='axone_capture_failed_training_payload_reader_plan' and plan['schema_version']==1 and
        plan['original_native_root']==reader.ROOT and plan['attempt_ids']==list(reader.CASES) and
        plan['models_executed'] is False and plan['new_training_performed'] is False and
        plan['original_native_failure_promoted'] is False and plan['native_execution_verified'] is False and
        plan['maximum_parallel_readers']==1 and plan['reader_limits']==dict(memory_bytes=8*GIB,maximum_processes=8,
            maximum_wall_seconds=14400,reserved_output_bytes=64*GIB,minimum_free_bytes=64*GIB),
        'capture_failed_dispatch_exact_plan')
    need(len(a.producer_root)==40 and all(c in '0123456789abcdef' for c in a.producer_root),'capture_failed_dispatch_exact_producer')
    out=a.output.resolve();need(not out.exists() and out.is_relative_to(CTL),'capture_failed_dispatch_fresh_output');out.mkdir()
    pool=DiskCapacity.create(out/'capacity',data,ARCHIVE,marker['volume_serial'],128*GIB)
    state=dict(kind='axone_capture_failed_payload_reader_dispatch',schema_version=1,finished=False,complete=False,
        producer_root=a.producer_root,models_executed=False,new_training_performed=False,
        original_native_failure_promoted=False,cases=[],plan=before)
    write(out/'initial.json',state)
    for attempt in plan['attempt_ids']:
        label=attempt+'-payload-analysis-'+str(a.analysis_number).zfill(2);output=data/'Experiments'/label
        need(not output.exists() and not (data/'Seals'/label).exists(),'capture_failed_dispatch_no_reader_overwrite')
        need(shutil.disk_usage(data).free>=128*GIB,'capture_failed_dispatch_disk_preflight')
        case_id=reader.CASES[attempt]
        ticket_path=pool.reserve(label,case_id,a.producer_root,64*GIB,str(uuid.uuid4()),purpose='analysis')
        admission=pool.admit(ticket_path,case_id=case_id,root_commit=a.producer_root,storage_id=ARCHIVE,
            minimum_bytes=64*GIB,purpose='analysis');write(out/(attempt+'-disk-admission.json'),admission)
        peak=0;stop=None
        with OwnedWorker(python=sys.executable,entry=own/'Analyze-Server15CaptureFailedTraining.py',
            arguments=['--attempt',attempt,'--output',str(output)],output=out/(attempt+'-job'),
            memory_bytes=8*GIB,maximum_processes=8,maximum_wall_seconds=14400) as worker:
            while True:
                used=tree_bytes([output]);peak=max(peak,used)
                if used>=64*GIB-4*1024**2: stop='capture_failed_reader_output_limit'
                elif shutil.disk_usage(data).free<64*GIB: stop='capture_failed_reader_disk_limit'
                job=worker.cancel() if stop else worker.poll()
                if job is not None: break
                time.sleep(.25)
        need(job['all_processes_closed'] is True,'capture_failed_dispatch_job_closure_unknown')
        if not (output/'result.json').exists():
            output.mkdir(exist_ok=True)
            write(output/'result.json',dict(kind='axone_capture_failed_training_payload_analysis',schema_version=1,
                analysis_complete=False,native_execution_verified=False,original_native_failure_promoted=False,
                model_executed=False,error=stop or job['execution'],recorded_after_actual_owned_job_closure=True))
        args=argparse.Namespace(data_root=data,archive_id=ARCHIVE,attempt=output,role='analysis',seal_id=label,
            maximum_bytes=64*GIB,maximum_files=1000000)
        with contextlib.redirect_stdout(io.StringIO()):
            seal.seal(args);pointer=data/'Seals'/label/'pointer.archive.json'
            seal.verify(argparse.Namespace(data_root=data,archive_id=ARCHIVE,verify_pointer=pointer,
                maximum_bytes=64*GIB,maximum_files=1000000))
        sealed=read(pointer);quantity=pool.commit_analysis_closed(read(ticket_path)['token'],sealed,job)
        result=read(output/'result.json')
        row=dict(attempt_id=attempt,analysis_pointer=str(pointer),analysis_pointer_record=record(pointer),owned_job=job,
            analysis_complete=result['analysis_complete'],native_execution_verified=result['native_execution_verified'],
            stop_reason=stop,peak_output_bytes=peak,quantity_commit=quantity)
        state['cases'].append(row);write(out/(attempt+'-result.json'),row)
        need(not quantity['over_capacity'] and not quantity['exceeded_reservation'] and stop is None and
            job['execution']=='completed' and job['returncode']==0 and result['analysis_complete'] is True and
            result['native_execution_verified'] is False and result['original_native_failure_promoted'] is False,
            'capture_failed_dispatch_payload_reader_failed_no_native_retry')
        need(record(plan_path)==before,'capture_failed_dispatch_plan_changed')
    with pool.transaction() as db: quantities=pool.quantities(db)
    state.update(finished=True,complete=True,quantities=quantities);write(out/'result.json',state);print(json.dumps(state));return 0


if __name__=='__main__': raise SystemExit(main())
