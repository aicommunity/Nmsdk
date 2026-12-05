"""Ten main P6 Native cases, all closed before independent readers."""
from __future__ import annotations

import argparse
import ctypes
from contextlib import redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import sys
import time
import traceback
from types import SimpleNamespace
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parents[3]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import run_main_evaluation_pipeline as case
from Scripts.StructTrain.AxoneTimeLearner import main_canonical_phase as matrix
from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_group_admission as admission
from Scripts.StructTrain.AxoneTimeLearner.main_evaluation_group_state import KIND
from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory
from Scripts.StructTrain.AxoneTimeLearner.main_evaluation_input_contract import verify as verify_input_contract
from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_first_execution as first_execution
from windows_group_reservation import GroupReservation,record,write
from windows_group_coordinator import GroupRun

h=case.h;GIB=case.GIB;META=case.META
REQUIRED_AVAILABLE_MEMORY=17*GIB
RESOURCE_WAIT_SECONDS=900.


def wait_for_group_memory(read_available,observe,*,clock=time.monotonic,sleep=time.sleep,timeout=RESOURCE_WAIT_SECONDS):
    started=clock();attempts=0;consecutive=0
    while True:
        elapsed=clock()-started
        h.need(elapsed<timeout,'main_eval_native_group_memory_wait_expired_before_workers')
        available=read_available();h.need(type(available) is int and available>=0,'main_eval_native_group_available_memory')
        attempts+=1;consecutive=consecutive+1 if available>=REQUIRED_AVAILABLE_MEMORY else 0
        value=dict(available_memory_bytes=available,required_memory_bytes=REQUIRED_AVAILABLE_MEMORY,
            elapsed_seconds=elapsed,observations=attempts,consecutive_adequate_observations=consecutive,memory_admitted=consecutive>=2)
        observe(value)
        if consecutive>=2:return value
        sleep(1.)


def group_identity(root,ids):
    h.need(type(root) is str and re.fullmatch('[0-9a-f]{40}',root) and
        type(ids) is list and len(ids)==10 and len(set(ids))==10 and set(ids)<=matrix.all_ids(),
        'main_eval_native_group_ten_unique_known_conditions')
    return 'p6-main-'+root[:8]+'-'+hashlib.sha256('\n'.join(ids).encode()).hexdigest()[:12]


def run(a):
    key=group_identity(a.root_commit,a.condition_ids)
    contexts={selected:case.context(SimpleNamespace(source_root=a.source_root,root_commit=a.root_commit,
        data_root=a.data_root,condition_id=selected)) for selected in a.condition_ids}
    c=contexts[a.condition_ids[0]];out=a.output.resolve()
    h.need(out.is_relative_to(c.data/'Experiments') and not out.exists(),'main_eval_native_group_fresh_output')
    out.mkdir()
    state=dict(kind=KIND,schema_version=1,analysis_complete=False,native_group_complete=False,
        all_owned_worker_jobs_closed=False,independent_evaluation_audit_complete=False,classification_attested=False,
        new_training=False,scientific_matrix_complete=False,root_commit=a.root_commit,
        producer_sha256=h.sha(Path(__file__).read_bytes()),cases={},finished=False,
        metadata_reservation_automatically_released=False)
    registry=None;acquired=False
    def save():write(out/'result.json',state,replace=True)
    try:
        with case.exclusive_dispatch(case.CONTROL/'local-evaluation-admission-worker.lock'):
            h.need(not (c.data/'Locks/native-worker.lock.group-active.json').exists(),'main_eval_native_group_unresolved_predecessor')
            case.CLAIMS.mkdir(exist_ok=True)
            protocol=c.source/case.binder.PROTOCOL;recipe=h.read(protocol)
            state['input_dependencies_before_claims']=verify_input_contract(recipe,c.source);save()
            requests=[];bindings={};specs={};workers=[];copies={};amount=0
            for selected,item in contexts.items():
                h.need(item.pool.directory==c.pool.directory and item.data==c.data,'main_eval_native_group_one_quantity_registry')
                limits=item.config['execution_limits'];test=admission.PREFIX+selected
                admission.condition_valid(recipe,item.config,test,limits['maximum_memory_bytes'],limits['maximum_wall_seconds'])
                claim_key,_=case.claims.primary_identity(selected,item.config['training_binding'])
                runtime=c.data/'Runtime'/('p6-main-'+item.attempt[3:])
                h.need((not (case.CLAIMS/claim_key).exists()or first_execution.available(item,a.root_commit)) and not runtime.exists() and
                    not (c.data/'NativeChecks'/item.attempt).exists() and not (c.data/'Seals'/item.attempt).exists() and
                    not (c.data/'Experiments'/('dispatch-'+item.attempt)).exists(),'main_eval_native_group_existing_attempt_no_retry')
                n=limits['maximum_primary_bytes']+GIB;amount+=n
                requests.append(dict(attempt_id=item.attempt,case_id=selected,root_commit=a.root_commit,amount=n,
                    owner_nonce=str(uuid.uuid4()),purpose='native'))
                copies[selected]=dict(directory=str(runtime))
            requests.append(dict(attempt_id=out.name,case_id='main_evaluation_native_group',root_commit=a.root_commit,
                amount=META,owner_nonce=str(uuid.uuid4()),purpose='analysis'))
            reader_reserve=20*META
            with c.pool.transaction() as db:q=c.pool.quantities(db)
            h.need(q['capacity_bytes']-q['reserved_bytes']-q['committed_bytes']>=amount+META+reader_reserve,
                'main_eval_native_group_aggregate_quantity')
            base_inventory=inventory(a.runtime.resolve(strict=True));runtime_bytes=sum(r['bytes'] for r in base_inventory.values())
            minimum=max(item.config['execution_limits']['minimum_free_bytes'] for item in contexts.values())
            h.need(10*runtime_bytes<=16*GIB and
                shutil.disk_usage(c.data).free>=minimum+amount+META+reader_reserve+10*runtime_bytes,
                'main_eval_native_group_aggregate_disk')
            registry=GroupReservation.create(c.data/'GroupWorkers'/key,c.data/'Locks/native-worker.lock',
                disk_capacity_bytes=META,memory_capacity_bytes=13*GIB,coordinator_memory_bytes=GIB//2,
                minimum_free_memory_bytes=4*GIB,minimum_free_disk_bytes=minimum,maximum_workers=10)
            registry.__enter__();acquired=True
            state['native_execution_status']='not_started';state['logical_processors']=os.cpu_count() or 0;save()
            h.need(state['logical_processors']>=10,'main_eval_native_group_cpu_before_claims')
            def available():
                memory=registry.api.Memory();memory.length=ctypes.sizeof(memory)
                registry.api.check(registry.api.memory_status(ctypes.byref(memory)));return int(memory.available_physical)
            def observe(field):
                def save_observation(value):state[field]=value;save()
                return save_observation
            wait_for_group_memory(available,observe('resources_before_claims'))
            tickets=c.pool.reserve_many(requests)
            state['metadata_ticket']={'path':str(tickets[out.name]),**case.record(tickets[out.name])}
            for ordinal,(selected,item) in enumerate(contexts.items()):
                binding=item.config['training_binding']
                claim=first_execution.acquire(item,a.root_commit)
                _,identity=case.claims.primary_identity(selected,binding)
                runtime=Path(copies[selected]['directory']);shutil.copytree(a.runtime,runtime)
                h.need(inventory(runtime)==base_inventory,'main_eval_native_group_runtime_copy_changed')
                copies[selected]['inventory']=base_inventory
                config_path=c.source/c.index['configurations'][selected]['workspace_path']
                bindings[selected]=dict(kind='axone_main_evaluation_group_slot_binding',schema_version=1,
                    condition=record(config_path),primary_claim=record(claim),capacity_ticket=record(tickets[item.attempt]),
                    ten_control_pointer=item.config['group_control_admission']['control_pointer'],training_identity=identity)
                limits=item.config['execution_limits']
                specs[selected]=dict(source_root=str(c.source),source_root_commit=a.root_commit,data_root=str(c.data),archive_id=h.ARCHIVE,
                    runtime=str(runtime),protocol=str(protocol),test_id=admission.PREFIX+selected,
                    output=str(c.data/'NativeChecks'/item.attempt),memory_bytes=limits['maximum_memory_bytes'],
                    wall_seconds=limits['maximum_wall_seconds'])
                arguments=['--source-root',str(c.source),'--runtime',str(runtime),'--cache',str(a.cache.resolve(strict=True)),
                    '--data-root',str(c.data),'--root-commit',a.root_commit,'--condition-id',selected,
                    '--capacity-reservation',str(tickets[item.attempt]),'--native-group-ticket','../native-'+str(ordinal)+'.json']
                workers.append(dict(case_id=selected,python=str(Path(sys.executable).resolve()),
                    entry=str(c.source/(h.SCRIPTS+'run_main_axone_evaluation_case.py')),arguments=arguments,
                    memory_bytes=5*GIB//4,maximum_processes=8,maximum_wall_seconds=limits['maximum_wall_seconds']+600))
                state['cases'][selected]=dict(attempt_id=item.attempt,claim_record=record(claim),
                    capacity_ticket=record(tickets[item.attempt]),runtime_directory=str(runtime))
            write(out/'runtime-copies.json',copies);write(out/'slot-specifications.json',specs);save()
            metadata=[out,registry.directory,*[c.data/'Experiments'/('dispatch-'+v.attempt) for v in contexts.values()],
                *[c.data/'Seals'/v.attempt for v in contexts.values()],*tickets.values()]
            wait_for_group_memory(available,observe('resources_before_workers'))
            stop=None;state['native_execution_status']='worker_start_pending';save()
            with GroupRun(registry,workers,META,before_workers=lambda r,m:
                admission.prepare_tickets(r,m,specs,bindings,c.seal)) as group:
                while True:
                    stop=case.guard_reason(case.tree_bytes(metadata),shutil.disk_usage(c.data).free,minimum)
                    report=group.cancel() if stop else group.poll()
                    if report is not None:break
                    time.sleep(.25)
            state.update(group_id=group.manifest['group_id'],all_owned_worker_jobs_closed=report['all_owned_worker_jobs_closed'],
                stop_reason=stop,native_execution_status='workers_closed' if report['all_owned_worker_jobs_closed'] else 'closure_unknown')
            write(out/'group-run.json',report)
            write(out/'group-capture.json',dict(directory=str(registry.directory),
                files=[record(p) for p in sorted(registry.directory.rglob('*')) if p.is_file()]))
            h.need(report['all_workers_completed'] is True and stop is None,'main_eval_native_group_worker_failure_no_retry')
            intervals={};jobs=set()
            for selected,item in contexts.items():
                dispatch=c.data/'Experiments'/('dispatch-'+item.attempt)/'state.json';d=h.read(dispatch)
                h.need(d['complete'] is True and d['native_checks_passed'] is True and d['native_process_closure_verified'] is True and
                    not d['quantity_commit']['over_capacity'] and not d['quantity_commit']['exceeded_reservation'],
                    'main_eval_native_group_dispatch_or_quantity')
                pointer=c.data/'Seals'/item.attempt/'pointer.archive.json'
                native=case.verified_native(item,pointer,a.root_commit,selected)
                process=h.read(native['gate']/'native-gate/process/result.json')
                h.need(process['all_processes_closed'] is True and process['validity']=='valid' and process['execution']=='completed',
                    'main_eval_native_group_inner_job_not_closed')
                intervals[selected]=[int(process['process_times'][k]) for k in ('creation_filetime','exit_filetime')]
                jobs.add(process['job_name'])
                state['cases'][selected].update(native_pointer=record(pointer),dispatch_state=record(dispatch),
                    native_manifest_sha256=native['pointer']['manifest']['sha256'])
            h.need(len(jobs)==10,'main_eval_native_group_distinct_inner_jobs')
            h.need(case.guard_reason(case.tree_bytes(metadata),shutil.disk_usage(c.data).free,minimum) is None,
                'main_eval_native_group_final_metadata_guard')
            h.need(all(inventory(Path(v['directory']))==v['inventory'] for v in copies.values()),'main_eval_native_group_runtime_changed')
            state.update(analysis_complete=True,native_group_complete=True,native_process_intervals_filetime=intervals,
                all_ten_native_processes_overlapped=max(v[0] for v in intervals.values())<min(v[1] for v in intervals.values()))
    except Exception:state['error']=traceback.format_exc()
    finally:
        if acquired:
            try:registry.__exit__(None,None,None)
            except Exception:state.update(analysis_complete=False,native_group_complete=False,host_lock_release_error=traceback.format_exc())
    state['finished']=True;save()
    with redirect_stdout(io.StringIO()):
        c.seal.seal(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,attempt=out,role='analysis',seal_id=out.name,
            maximum_bytes=META,maximum_files=1000000))
        c.seal.verify(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,verify_pointer=c.data/'Seals'/out.name/'pointer.archive.json',
            maximum_bytes=META,maximum_files=1000000))
    return state


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source-root','runtime','cache','data-root','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--root-commit',required=True);p.add_argument('--condition-ids',nargs=10,required=True)
    a=p.parse_args();value=run(a)
    print(json.dumps({k:value.get(k) for k in ('analysis_complete','native_group_complete','all_ten_native_processes_overlapped','error')}))
    return 0 if value['native_group_complete'] else 1


if __name__=='__main__':raise SystemExit(main())
