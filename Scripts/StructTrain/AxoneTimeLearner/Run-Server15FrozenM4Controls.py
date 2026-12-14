"""One serial and the declared parallel M4 controls with separate evidence."""
from __future__ import annotations
import argparse
from contextlib import redirect_stdout
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import traceback
from types import SimpleNamespace
import uuid

sys.path[:0]=[r'C:\Projects\nmsdk-axone-sdks\2d04abb4',r'C:\Projects\nmsdk-axone-sdks\2d04abb4\Scripts\StructTrain\AxoneTimeLearner']
sys.path.insert(0,str(Path(__file__).parent))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from windows_group_reservation import GroupReservation,load,need,record,write
from windows_group_coordinator import GroupRun
from windows_owned_worker import OwnedWorker
from main_capacity import DiskCapacity,record as capacity_record
from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory
from Scripts.StructTrain.TimeLearner.runtime import source_closure
import frozen_m4_control_execution as e
from frozen_m4_control_group import prepare_tickets

ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'


def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path); value=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value); return value


def seal_attempt(adapter,data,attempt,role):
    with redirect_stdout(io.StringIO()):
        adapter.seal(SimpleNamespace(data_root=data,archive_id=ARCHIVE,attempt=attempt,role=role,
            seal_id=attempt.name,maximum_bytes=16*1024**3,maximum_files=100000))
        pointer=data/'Seals'/attempt.name/'pointer.archive.json'
        adapter.verify(SimpleNamespace(data_root=data,archive_id=ARCHIVE,verify_pointer=pointer,
            maximum_bytes=16*1024**3,maximum_files=100000))
    return pointer


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sequence-owner',type=Path,required=True)
    parser.add_argument('--expected-sequence-root',required=True)
    args=parser.parse_args();sys.dont_write_bytecode=True
    need(socket.gethostname().upper()=='AQUA3060','native_control_server15_required')
    ctx=e.context();authorization=e.authorize_boundary(args.sequence_owner,args.expected_sequence_root,verify_seals=True)
    args.root_commit=e.ROOT
    source=e.SDK;runtime=e.RUNTIME;cache=e.CACHE;data=e.D;out=data/'Experiments'/e.EXECUTION;short=e.ROOT[:8]
    original_source=source_closure(source)
    need(original_source['root']['head']==e.ROOT and all(v['status']=='' for v in original_source.values()),'native_control_exact_frozen_source')
    need(out.is_relative_to(data/'Experiments') and not out.exists(),'native_control_fresh_execution_output')
    out.mkdir(parents=True)
    result={'kind':'axone_native_group_control_execution','schema_version':1,'analysis_complete':False,
        'external_dispatch_profile':e.PROFILE,'producer_root_commit':ctx['root'],'boundary':authorization,'root_commit':args.root_commit,'native_controls_complete':False,'classification_evaluated':False,
        'scientific_group_execution_accepted':False,'independent_group_audit_complete':False,
        'auxiliary_controller_process_closure_captured':False,'cases':{}}
    try:
        plan_path=e.REVIEW/'plan.json';plan=ctx['plan']
        count=plan.get('parallel_workers',3);need(type(count) is int and count in (3,10),'native_control_worker_count')
        need(plan['runtime_execution_allowed'] is True and plan['case_ids']==['serial_0',*['parallel_'+str(i) for i in range(count)]],
             'native_control_declared_cases')
        result['parallel_workers']=count;total=count+1
        protocol_path=e.g.PROTOCOL;recipe=ctx['recipe']
        need(recipe['protocol_id']=='P5-local-m4-observer-control-v3','native_control_protocol')
        adapter=module(source/(SCRIPTS+'Seal-Server15Attempt.py'),'native_control_execution_sealer')
        _,marker,_=adapter.root_identity(data,ARCHIVE)
        pool=DiskCapacity(recipe['capacity_policy']['registry_directory'])
        need(capacity_record(pool.directory/'capability.json')==recipe['capacity_policy']['capability_record'] and
             pool.capability['volume_serial']==marker['volume_serial'],'native_control_capacity_policy')
        limits=recipe['execution_limits']; amount=limits['maximum_primary_bytes']+1024**3
        with pool.transaction() as connection: quantity=pool.quantities(connection)
        need(quantity['capacity_bytes']-quantity['reserved_bytes']-quantity['committed_bytes']>=total*amount,
             'native_control_total_primary_quantity')
        base_inventory=inventory(runtime); runtime_bytes=sum(r['bytes'] for r in base_inventory.values())
        need(total*runtime_bytes<=plan['maximum_runtime_copy_bytes'] and
             shutil.disk_usage(data).free>=plan['minimum_free_bytes']+total*amount+total*runtime_bytes+plan['group_metadata_reserved_bytes'],
             'native_control_aggregate_disk_preflight')
        need(not (data/'GroupWorkers/ngc-2d04abb4-01').exists(),'native_control_group_never_repeated')
        for case in plan['case_ids']:
            suffix=e.labels(case);attempt='ngc-2d04abb4-'+suffix+'-01'
            for path in (data/'NativeChecks'/attempt,data/'Seals'/attempt,data/'Runtime'/('ngc-2d04abb4-'+suffix),
                data/'Reservations/MainDisk'/(attempt+'.json'),data/'Experiments'/('ngc-2d04abb4-'+suffix+'-analysis-01')):
                need(not path.exists(),'native_control_all_attempts_fresh')
        requests={};specs={};runtime_records={}
        for case in plan['case_ids']:
            suffix='s0' if case=='serial_0' else 'p'+case[-1]
            attempt_id='ngc-'+short+'-'+suffix+'-01'
            private_runtime=data/'Runtime'/('ngc-'+short+'-'+suffix)
            need(not private_runtime.exists() and not (data/'NativeChecks'/attempt_id).exists() and
                 not (data/'Seals'/attempt_id).exists(),'native_control_no_retry_or_reused_runtime')
            shutil.copytree(runtime,private_runtime)
            actual=inventory(private_runtime); need(actual==base_inventory,'native_control_runtime_copy_changed')
            runtime_records[case]={'directory':str(private_runtime),'inventory':actual}
            capacity=pool.reserve(attempt_id,'native_group_m4_control',args.root_commit,amount,str(uuid.uuid4()))
            request=e.request_value(case,record(capacity),ctx,args.sequence_owner,args.expected_sequence_root)
            path=out/('request-'+case+'.json'); write(path,request); requests[case]=path
            specs[case]=dict(source_root=str(source),source_root_commit=args.root_commit,data_root=str(data),archive_id=ARCHIVE,
                runtime=str(private_runtime),protocol=str(protocol_path),test_id=request['selected_test_id'],
                output=str(data/'NativeChecks'/attempt_id),memory_bytes=limits['maximum_memory_bytes'],
                wall_seconds=limits['maximum_wall_seconds'])
            result['cases'][case]={'request':record(path),'attempt_id':attempt_id}
        write(out/'runtime-copies.json',runtime_records); result['plan']=record(plan_path); result['protocol']=record(protocol_path)
        entry=e.g.slot_entry()
        environment=dict(os.environ); environment['PATH']=str(Path(GIT).parent)+os.pathsep+environment.get('PATH','')
        os.environ['PATH']=environment['PATH']; os.environ['GIT_OPTIONAL_LOCKS']='0'

        def audit(case,slot_directory):
            e.authorize_boundary(args.sequence_owner,args.expected_sequence_root)
            state=load(slot_directory/'slot-result.json')
            need(state['complete'] is True and state['native_checks_passed'] is True,'native_control_slot_failed:'+case)
            analysis=data/'Experiments'/('ngc-'+short+'-'+('s0' if case=='serial_0' else 'p'+case[-1])+'-analysis-01')
            command=[sys.executable,'-I','-S','-B',str(source/(SCRIPTS+'Analyze-Server15LocalFeedbackM4Control.py')),
                '--data-root',str(data),'--archive-id',ARCHIVE,'--gate-pointer',state['native_pointer']['path'],
                '--baseline-pointer',str(data/plan['baseline_pointer_relative']),'--archive-adapter',str(source/(SCRIPTS+'Seal-Server15Attempt.py')),
                '--archive-adapter-sha256',record(source/(SCRIPTS+'Seal-Server15Attempt.py'))['sha256'],'--output',str(analysis)]
            with (out/(case+'-audit.stdout.log')).open('xb') as stdout,(out/(case+'-audit.stderr.log')).open('xb') as stderr:
                completed=subprocess.run(command,stdout=stdout,stderr=stderr,env=environment,creationflags=subprocess.CREATE_NO_WINDOW)
            need((analysis/'result.json').exists(),'native_control_individual_analysis_terminal_missing')
            pointer=seal_attempt(adapter,data,analysis,'analysis')
            result['cases'][case].update(slot_directory=str(slot_directory),native_pointer=state['native_pointer'],
                analysis_pointer=record(pointer),independent_analysis_complete=load(analysis/'result.json')['analysis_complete'])
            need(completed.returncode==0 and result['cases'][case]['independent_analysis_complete'] is True,
                 'native_control_independent_analysis_failed:'+case)

        serial=OwnedWorker(python=sys.executable,entry=entry,arguments=['--request',str(requests['serial_0'])],
            output=out/'serial-process',memory_bytes=plan['worker_tree_memory_bytes'],maximum_processes=8,
            maximum_wall_seconds=plan['worker_maximum_wall_seconds'])
        serial_result=serial.wait()
        need(serial_result['all_processes_closed'] is True and serial_result['validity']=='valid' and
             serial_result['execution']=='completed','native_control_serial_outer_job_failed')
        audit('serial_0',serial.output)
        e.authorize_boundary(args.sequence_owner,args.expected_sequence_root)
        registry=GroupReservation.create(data/'GroupWorkers'/('ngc-'+short+'-01'),data/'Locks'/'native-worker.lock',
            disk_capacity_bytes=plan['group_metadata_capacity_bytes'],memory_capacity_bytes=plan['group_memory_capacity_bytes'],
            coordinator_memory_bytes=plan['coordinator_memory_bytes'],minimum_free_memory_bytes=plan['minimum_free_memory_bytes'],
            minimum_free_disk_bytes=plan['minimum_free_bytes'],maximum_workers=count)
        workers=[]
        for i in range(count):
            case='parallel_'+str(i)
            workers.append(dict(case_id=case,python=str(Path(sys.executable).resolve()),entry=str(entry),
                arguments=['--request',str(requests[case]),'--native-group-ticket','../native-'+str(i)+'.json'],
                memory_bytes=plan['worker_tree_memory_bytes'],maximum_processes=8,
                maximum_wall_seconds=plan['worker_maximum_wall_seconds']))
        with registry:
            with GroupRun(registry,workers,plan['group_metadata_reserved_bytes'],before_workers=lambda r,m:
                prepare_tickets(r,m,{k:specs[k] for k in ['parallel_'+str(i) for i in range(count)]},{k:requests[k] for k in ['parallel_'+str(i) for i in range(count)]})) as run:
                group_result=run.wait()
        write(out/'group-run.json',group_result)
        need(group_result['all_workers_completed'] is True,'native_control_parallel_outer_job_failed')
        for i in range(count): audit('parallel_'+str(i),run.workers['parallel_'+str(i)].output)
        captured=[]
        for path in sorted(registry.directory.rglob('*')):
            if path.is_file(): captured.append(record(path))
        write(out/'group-capture.json',{'directory':str(registry.directory),'files':captured})
        need(all(inventory(Path(row['directory']))==row['inventory'] for row in runtime_records.values()),
             'native_control_runtime_changed_after_execution')
        need(source_closure(source)==original_source,'native_control_frozen_source_changed')
        e.authorize_boundary(args.sequence_owner,args.expected_sequence_root)
        result.update(analysis_complete=True,native_controls_complete=True,group_id=run.manifest['group_id'],
            group_registry=str(registry.directory),group_capture=record(out/'group-capture.json'),
            serial_outer_job=record(serial.output/'result.json'),cases_complete=total,windows_per_case=9)
    except Exception: result['error']=traceback.format_exc()
    write(out/'result.json',result)
    print(json.dumps({k:result.get(k) for k in ('analysis_complete','cases_complete','native_controls_complete','error')}))
    return 0 if result['analysis_complete'] else 1


if __name__=='__main__': raise SystemExit(main())
