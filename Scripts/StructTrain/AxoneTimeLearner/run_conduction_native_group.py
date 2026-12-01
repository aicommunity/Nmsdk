"""Run a declared P1 batch; preserve every member after all owned Jobs close."""
from __future__ import annotations
import argparse
import ctypes
from contextlib import redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import sys
import time
import traceback
from types import SimpleNamespace
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from Scripts.StructTrain.AxoneTimeLearner import conduction_execution as x
from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory
from Scripts.StructTrain.AxoneTimeLearner.windows_group_reservation import GroupReservation,record,write
from Scripts.StructTrain.AxoneTimeLearner.windows_group_coordinator import GroupRun

def group_identity(root,ids,recipe):
    x.admission.batch_valid(recipe,ids)
    return 'p1oe-'+root[:8]+'-'+hashlib.sha256('\n'.join(sorted(ids)).encode()).hexdigest()[:12]

def run(a):
    h=x.h;r=x.r
    contexts={i:x.context(SimpleNamespace(**vars(a),condition_id=i)) for i in a.condition_ids}
    c=contexts[a.condition_ids[0]];key=group_identity(a.root_commit,a.condition_ids,c.recipe)
    out=a.output.resolve();h.need(out.is_relative_to(c.data/'Experiments') and not out.exists(),'conduction_group_fresh_output')
    out.mkdir();state=dict(kind=x.GROUP_KIND,schema_version=1,analysis_complete=False,native_group_complete=False,
        root_commit=a.root_commit,producer_sha256=h.sha(Path(__file__).read_bytes()),all_owned_worker_jobs_closed=False,
        cases={},finished=False,classification_evaluated=False,learning_performed=False,scientific_matrix_complete=False,
        metadata_reservation_automatically_released=False,runtime_reservation_automatically_released=False,
        independent_conduction_analysis_complete=False)
    registry=None;acquired=False
    def save():write(out/'result.json',state,replace=True)
    try:
        with x.exclusive_dispatch(r.control.CONTROL/'conduction-dispatch-worker.lock'):
            h.need(not (c.data/'Locks/native-worker.lock.group-active.json').exists(),'conduction_group_unresolved_predecessor')
            r.CLAIMS.mkdir(exist_ok=True);requests=[];bindings={};specs={};workers=[];copies={};amount=0
            native_protocol=c.source/r.PROTOCOL
            for selected,item in contexts.items():
                h.need(item.pool.directory==c.pool.directory and item.data==c.data and item.trees==c.trees,'conduction_group_one_profile_and_registry')
                identity,_=x.claims.identity(item.original,item.trees,item.cpp)
                runtime=c.data/'Runtime'/('p1-'+item.attempt)
                h.need(not (r.CLAIMS/identity).exists() and not runtime.exists() and
                    not (c.data/'NativeChecks'/item.attempt).exists() and not (c.data/'Seals'/item.attempt).exists() and
                    not (c.data/'Experiments'/('dispatch-'+item.attempt)).exists(),'conduction_group_existing_primary_no_retry')
                n=item.config['execution_limits']['maximum_primary_bytes']+x.GIB;amount+=n
                requests.append(dict(attempt_id=item.attempt,case_id=selected,root_commit=a.root_commit,amount=n,
                    owner_nonce=str(uuid.uuid4()),purpose='native'))
                copies[selected]=dict(directory=str(runtime))
            count=len(contexts);base_inventory=inventory(a.runtime.resolve(strict=True))
            runtime_bytes=count*sum(v['bytes'] for v in base_inventory.values())
            meta_id=key+'-meta-01';runtime_id=key+'-runtime-01'
            for attempt,case_id,size in ((meta_id,'p1_conduction_group_metadata',x.META),(runtime_id,'p1_retained_runtime_copies',runtime_bytes)):
                requests.append(dict(attempt_id=attempt,case_id=case_id,root_commit=a.root_commit,amount=size,
                    owner_nonce=str(uuid.uuid4()),purpose='analysis'))
            minimum=max(v.config['execution_limits']['minimum_free_bytes'] for v in contexts.values())
            future_readers=(count+2)*x.META
            with c.pool.transaction() as db:q=c.pool.quantities(db)
            h.need(q['capacity_bytes']-q['reserved_bytes']-q['committed_bytes']>=amount+x.META+runtime_bytes+future_readers,
                'conduction_group_aggregate_quantity')
            h.need(runtime_bytes<=16*x.GIB and shutil.disk_usage(c.data).free>=minimum+amount+x.META+runtime_bytes+future_readers,
                'conduction_group_aggregate_disk')
            registry=GroupReservation.create(c.data/'GroupWorkers'/key,c.data/'Locks/native-worker.lock',
                disk_capacity_bytes=x.META,memory_capacity_bytes=13*x.GIB,coordinator_memory_bytes=x.GIB//2,
                minimum_free_memory_bytes=4*x.GIB,minimum_free_disk_bytes=minimum,maximum_workers=10)
            registry.__enter__();acquired=True
            memory=registry.api.Memory();memory.length=ctypes.sizeof(memory)
            registry.api.check(registry.api.memory_status(ctypes.byref(memory)))
            h.need((os.cpu_count() or 0)>=10 and memory.available_physical>=17*x.GIB,'conduction_group_cpu_and_memory')
            tickets=c.pool.reserve_many(requests)
            state.update(metadata_ticket=record(tickets[meta_id]),runtime_ticket=record(tickets[runtime_id]),reserved_runtime_bytes=runtime_bytes)
            for ordinal,(selected,item) in enumerate(contexts.items()):
                claim=x.claim(item,a.root_commit,acquire=True);runtime=Path(copies[selected]['directory'])
                shutil.copytree(a.runtime,runtime);h.need(inventory(runtime)==base_inventory,'conduction_group_runtime_copy_changed')
                copies[selected]['inventory']=base_inventory
                bindings[selected]=dict(kind='axone_conduction_group_slot_binding',schema_version=1,
                    condition=record(c.source/c.index['configurations'][selected]['workspace_path']),primary_claim=record(claim),
                    capacity_ticket=record(tickets[item.attempt]),ten_control_pointer=item.config['group_control_admission']['control_pointer'])
                limits=item.config['execution_limits']
                specs[selected]=dict(source_root=str(c.source),source_root_commit=a.root_commit,data_root=str(c.data),archive_id=h.ARCHIVE,
                    runtime=str(runtime),protocol=str(native_protocol),test_id=r.e.PREFIX+selected,output=str(c.data/'NativeChecks'/item.attempt),
                    memory_bytes=limits['maximum_memory_bytes'],wall_seconds=limits['maximum_wall_seconds'])
                args=['--source-root',str(c.source),'--data-root',str(c.data),'--runtime',str(runtime),'--cache',str(a.cache.resolve(strict=True)),
                    '--root-commit',a.root_commit,'--condition-id',selected,'--capacity-reservation',str(tickets[item.attempt]),
                    '--native-group-ticket','../native-'+str(ordinal)+'.json']
                workers.append(dict(case_id=selected,python=str(Path(sys.executable).resolve()),
                    entry=str(c.source/(h.SCRIPTS+'run_conduction_case.py')),arguments=args,memory_bytes=5*x.GIB//4,
                    maximum_processes=8,maximum_wall_seconds=limits['maximum_wall_seconds']+600))
                state['cases'][selected]=dict(attempt_id=item.attempt,claim_record=record(claim),capacity_ticket=record(tickets[item.attempt]),
                    runtime_directory=str(runtime),native_checks_passed=False)
            write(out/'runtime-copies.json',copies);write(out/'slot-specifications.json',specs);save()
            metadata=[out,registry.directory,*[c.data/'Experiments'/('dispatch-'+v.attempt) for v in contexts.values()],
                *[c.data/'Seals'/v.attempt for v in contexts.values()],*tickets.values()]
            with GroupRun(registry,workers,x.META,before_workers=lambda res,manifest:
                x.admission.prepare_tickets(res,manifest,specs,bindings,c.seal)) as group:
                while True:
                    stop=x.guard_reason(x.tree_bytes(metadata),shutil.disk_usage(c.data).free,minimum)
                    report=group.cancel() if stop else group.poll()
                    if report is not None:break
                    time.sleep(.25)
            state.update(group_id=group.manifest['group_id'],all_owned_worker_jobs_closed=report['all_owned_worker_jobs_closed'],stop_reason=stop)
            write(out/'group-run.json',report)
            write(out/'group-capture.json',dict(directory=str(registry.directory),files=[record(p) for p in sorted(registry.directory.rglob('*')) if p.is_file()]))
            h.need(report['all_owned_worker_jobs_closed'] is True and stop is None,'conduction_group_resource_stop')
            # Ordinary member failures are retained; they do not cancel another
            # running condition and do not suppress its valid capture.
            intervals={};jobs=set()
            for selected,item in contexts.items():
                row=state['cases'][selected];dispatch=c.data/'Experiments'/('dispatch-'+item.attempt)/'state.json'
                try:
                    d=h.read(dispatch);row['dispatch_state']=record(dispatch)
                    h.need(d['complete'] is True and d['native_process_closure_verified'] is True,'conduction_member_capture_incomplete')
                    pointer=c.data/'Seals'/item.attempt/'pointer.archive.json'
                    with redirect_stdout(io.StringIO()):
                        c.seal.verify(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,verify_pointer=pointer,maximum_bytes=64*x.GIB,maximum_files=1000000))
                    p=h.read(pointer);row.update(native_pointer=record(pointer),native_manifest_sha256=p['manifest']['sha256'])
                    h.need(not d['quantity_commit']['over_capacity'] and not d['quantity_commit']['exceeded_reservation'],
                        'conduction_member_quantity_overrun')
                    native=x.verified_native(item,pointer,a.root_commit)
                    process=h.read(native['gate']/'native-gate/process/result.json')
                    h.need(process['all_processes_closed'] is True and process['validity']=='valid' and process['execution']=='completed',
                        'conduction_member_inner_job')
                    intervals[selected]=[int(process['process_times'][k]) for k in ('creation_filetime','exit_filetime')]
                    jobs.add(process['job_name']);row['native_checks_passed']=True
                except Exception:row['error']=traceback.format_exc()
                save()
            h.need(len(jobs)==len(intervals),'conduction_group_inner_jobs_reused')
            h.need(x.guard_reason(x.tree_bytes(metadata),shutil.disk_usage(c.data).free,minimum) is None,'conduction_final_metadata_guard')
            h.need(all(inventory(Path(v['directory']))==v['inventory'] for v in copies.values()),'conduction_group_runtime_changed')
            state.update(analysis_complete=True,native_group_complete=True,all_native_cases_passed=all(v['native_checks_passed'] for v in state['cases'].values()),
                native_process_intervals_filetime=intervals,actual_native_workers=count,
                all_declared_native_processes_overlapped=len(intervals)==count and
                    max(v[0] for v in intervals.values())<min(v[1] for v in intervals.values()))
    except Exception:state['error']=traceback.format_exc()
    finally:
        if acquired:
            try:registry.__exit__(None,None,None)
            except Exception:state.update(analysis_complete=False,native_group_complete=False,host_lock_release_error=traceback.format_exc())
    state['finished']=True;save()
    with redirect_stdout(io.StringIO()):
        c.seal.seal(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,attempt=out,role='analysis',seal_id=out.name,maximum_bytes=x.META,maximum_files=1000000))
        c.seal.verify(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,verify_pointer=c.data/'Seals'/out.name/'pointer.archive.json',maximum_bytes=x.META,maximum_files=1000000))
    return state

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('source-root','data-root','runtime','cache','output'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--root-commit',required=True);p.add_argument('--condition-ids',nargs='+',required=True)
    v=run(p.parse_args());print(json.dumps({k:v.get(k) for k in ('native_group_complete','all_native_cases_passed','error')}))
    return 0 if v['native_group_complete'] else 1
if __name__=='__main__':raise SystemExit(main())
