"""Ten independent P4 native cases, all closed before any training reader."""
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

sys.path.insert(0,str(Path(__file__).resolve().parents[3]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import main_canonical_phase as phase
import run_main_matrix_case as case
from Scripts.StructTrain.AxoneTimeLearner import main_group_admission as admission
from Scripts.StructTrain.AxoneTimeLearner.main_native_group_state import KIND
from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory
from windows_group_reservation import GroupReservation,record,write
from windows_group_coordinator import GroupRun

h=phase.h;GIB=case.GIB;META=128*1024**2
REQUIRED_AVAILABLE_MEMORY=17*GIB
RESOURCE_WAIT_SECONDS=900.


def wait_for_group_memory(read_available,observe,*,clock=time.monotonic,sleep=time.sleep,timeout=RESOURCE_WAIT_SECONDS):
    """Wait for two adequate samples without creating a primary claim or worker."""
    started=clock();attempts=0;consecutive=0
    while True:
        elapsed=clock()-started
        h.need(elapsed<timeout,'main_native_group_memory_wait_expired_before_workers')
        available=read_available()
        h.need(type(available) is int and available>=0,'main_native_group_invalid_available_memory')
        attempts+=1;consecutive=consecutive+1 if available>=REQUIRED_AVAILABLE_MEMORY else 0
        observation=dict(available_memory_bytes=available,required_memory_bytes=REQUIRED_AVAILABLE_MEMORY,
            elapsed_seconds=elapsed,observations=attempts,consecutive_adequate_observations=consecutive,
            memory_admitted=consecutive>=2)
        observe(observation)
        if consecutive>=2:return observation
        sleep(1.)


def group_identity(root_commit,ids):
    h.need(type(ids) is list and len(ids)==10 and len(set(ids))==10 and set(ids)<=phase.all_ids(),
        'main_native_group_ten_unique_known_conditions')
    canonical=[i in phase.canonical_ids() for i in ids]
    h.need(all(canonical) or not any(canonical),'main_native_group_cannot_mix_phases')
    digest=hashlib.sha256('\n'.join(ids).encode()).hexdigest()[:12]
    return 'p4-'+root_commit[:8]+'-'+digest


def metadata_guard(used,free,minimum):
    if used>=META-case.STOP_MARGIN:return 'main_native_group_metadata_threshold'
    if free<minimum:return 'main_native_group_free_disk_threshold'
    return None


def run(a):
    key=group_identity(a.root_commit,a.condition_ids)
    base=dict(vars(a));base['canonical_phase_pointer']=a.canonical_phase_pointer
    contexts={i:case.context(SimpleNamespace(**{**base,'condition_id':i})) for i in a.condition_ids}
    c=contexts[a.condition_ids[0]];out=a.output.resolve()
    recovering=c.prestart_recovery is not None
    h.need(all((v.prestart_recovery is not None)==recovering for v in contexts.values()),'main_native_group_one_prestart_mode')
    if recovering:
        import prestart_training_recovery as prestart
        import prestart_group_admission as recovery_group
        h.need(set(contexts)==set(prestart.IDS),'main_native_group_prestart_fixed_ten')
        key+='-prestart02'
    profile=getattr(a,'registered_supervision_profile',None)
    if profile is not None:
        import registered_capture_supervision as registered
        for selected in a.condition_ids:
            registered.admit(profile,source=c.source,protocol=c.source/(h.BASE+'protocols/P4-main-axone-training-v3.json'),
                selected_test_id='P4Main/AxoneMainStudy.TrainAndExportDeclaredCondition/'+selected,data=c.data,seal=c.seal)
    h.need(out.is_relative_to(c.data/'Experiments') and not out.exists(),'main_native_group_fresh_primary_output')
    out.mkdir()
    state={'kind':KIND,'schema_version':1,'analysis_complete':False,'native_group_complete':False,
        'all_owned_worker_jobs_closed':False,'independent_training_audit_complete':False,
        'classification_evaluated':False,'scientific_matrix_complete':False,'root_commit':a.root_commit,
        'producer_sha256':h.sha(Path(__file__).read_bytes()),'cases':{},'finished':False,
        'controller_process_closure_captured':False,'metadata_reservation_automatically_released':False}
    if profile is not None:
        state['auxiliary_group_producer']=dict(root_commit=registered.read(profile)['actor_root_commit'],
            workspace_path=h.SCRIPTS+'run_main_native_group.py',**case.record(Path(__file__)),
            registered_supervision_profile=dict(path=str(profile.resolve(strict=True)),**case.record(profile)),
            original_compiled_source_changed=False)
    if recovering:
        h.need(profile is not None,'main_native_group_prestart_requires_registered_supervision')
        state['prestart_recovery']=dict(plan=record(a.prestart_recovery_plan.resolve(strict=True)),
            bin_commit=a.prestart_recovery_bin_commit,original_cpp_started=False,primary_claims_released=False)
    registry=None;registry_acquired=False
    def save():write(out/'result.json',state,replace=True)
    try:
        with case.exclusive_dispatch(case.CONTROL/'local-evaluation-admission-worker.lock'):
            h.need(not (c.data/'Locks/native-worker.lock.group-active.json').exists(),'main_native_group_unresolved_predecessor')
            case.CLAIMS.mkdir(exist_ok=True)
            requests=[];bindings={};specs={};workers=[];copies={};amount=0
            native_protocol=c.source/(h.BASE+'protocols/P4-main-axone-training-v3.json')
            recipe=h.read(native_protocol)
            for selected,item in contexts.items():
                h.need(item.pool.directory==c.pool.directory and item.data==c.data,'main_native_group_one_quantity_registry')
                test='P4Main/AxoneMainStudy.TrainAndExportDeclaredCondition/'+selected
                limits=item.config['execution_limits']
                admission.condition_valid(recipe,item.config,test,limits['maximum_memory_bytes'],limits['maximum_wall_seconds'])
                claim_key,_=case.claims.identity(item.condition,item.config['receiver_reference']['archive_sha256'])
                runtime=c.data/'Runtime'/('p4-'+item.attempt[3:])
                if recovering:
                    original_claim=case.claims.existing(case.CLAIMS,item.condition,item.config['receiver_reference']['archive_sha256'],
                        item.prestart_recovery['original_attempt_id'])
                    h.need(record(original_claim)==item.prestart_recovery['original_primary_claim'] and
                        not prestart.successor_guard_path(item.prestart_recovery).parent.exists(),
                        'main_native_group_prestart_original_claim_or_successor_changed')
                h.need((recovering or not (case.CLAIMS/claim_key).exists()) and not runtime.exists() and
                    not (c.data/'NativeChecks'/item.attempt).exists() and not (c.data/'Seals'/item.attempt).exists() and
                    not (c.data/'Experiments'/('dispatch-'+item.attempt)).exists(),'main_native_group_existing_attempt_no_retry')
                n=limits['maximum_primary_bytes']+GIB;amount+=n
                requests.append(dict(attempt_id=item.attempt,case_id=selected,root_commit=a.root_commit,amount=n,
                    owner_nonce=str(uuid.uuid4()),purpose='native'))
                copies[selected]={'directory':str(runtime)}
            meta_id=out.name if recovering else key+'-meta-01'
            requests.append(dict(attempt_id=meta_id,case_id='main_native_group',root_commit=a.root_commit,amount=META,
                owner_nonce=str(uuid.uuid4()),purpose='analysis'))
            # Keep capacity for one heavy reader and all ten retained reader metadata allocations.
            reader_reserve=case.ANALYSIS_BYTES+10*case.META_BYTES
            with c.pool.transaction() as db:q=c.pool.quantities(db)
            h.need(q['capacity_bytes']-q['reserved_bytes']-q['committed_bytes']>=amount+META+reader_reserve,
                'main_native_group_aggregate_quantity_preflight')
            base_inventory=inventory(a.runtime.resolve(strict=True));runtime_bytes=sum(r['bytes'] for r in base_inventory.values())
            minimum=max(item.config['execution_limits']['minimum_free_bytes'] for item in contexts.values())
            h.need(10*runtime_bytes<=16*GIB and shutil.disk_usage(c.data).free>=minimum+amount+META+reader_reserve+10*runtime_bytes,
                'main_native_group_aggregate_disk_preflight')
            registry=GroupReservation.create(c.data/'GroupWorkers'/key,c.data/'Locks/native-worker.lock',
                disk_capacity_bytes=META,memory_capacity_bytes=13*GIB,coordinator_memory_bytes=GIB//2,
                minimum_free_memory_bytes=4*GIB,minimum_free_disk_bytes=minimum,maximum_workers=10)
            # Own the real host lock before publishing claims or capacity tickets.
            registry.__enter__();registry_acquired=True
            state['native_execution_status']='not_started';state['logical_processors']=os.cpu_count() or 0;save()
            h.need(state['logical_processors']>=10,'main_native_group_cpu_before_claims')
            def available_memory():
                memory=registry.api.Memory();memory.length=ctypes.sizeof(memory)
                registry.api.check(registry.api.memory_status(ctypes.byref(memory)))
                return int(memory.available_physical)
            def observe_memory(field):
                def observe(value):state[field]=value;save()
                return observe
            wait_for_group_memory(available_memory,observe_memory('resources_before_claims'))
            tickets=c.pool.reserve_many(requests);state['metadata_ticket']={'path':str(tickets[meta_id]),**case.record(tickets[meta_id])}
            for ordinal,(selected,item) in enumerate(contexts.items()):
                if recovering:
                    successor_claim=prestart.acquire_successor(item.prestart_recovery)
                    claim=Path(item.prestart_recovery['original_primary_claim']['path'])
                else:
                    claim=case.claims.acquire(case.CLAIMS,item.condition,item.config['receiver_reference']['archive_sha256'],a.root_commit,item.attempt)
                runtime=Path(copies[selected]['directory']);shutil.copytree(a.runtime,runtime)
                h.need(inventory(runtime)==base_inventory,'main_native_group_runtime_copy_changed')
                copies[selected]['inventory']=base_inventory
                config_path=c.source/c.index['configurations'][selected]['workspace_path']
                phase_record=record(a.canonical_phase_pointer.resolve(strict=True)) if a.canonical_phase_pointer is not None else None
                bindings[selected]={'kind':'axone_main_group_slot_binding','schema_version':1,'condition':record(config_path),
                    'primary_claim':record(claim),'capacity_ticket':record(tickets[item.attempt]),
                    'ten_control_pointer':item.config['group_control_admission']['control_pointer'],
                    'canonical_phase_pointer':phase_record}
                if recovering:
                    bindings[selected]['prestart_recovery']=dict(plan=record(a.prestart_recovery_plan.resolve(strict=True)),
                        bin_commit=a.prestart_recovery_bin_commit,successor_claim=record(successor_claim))
                limits=item.config['execution_limits'];test='P4Main/AxoneMainStudy.TrainAndExportDeclaredCondition/'+selected
                specs[selected]=dict(source_root=str(c.source),source_root_commit=a.root_commit,data_root=str(c.data),archive_id=h.ARCHIVE,
                    runtime=str(runtime),protocol=str(native_protocol),test_id=test,output=str(c.data/'NativeChecks'/item.attempt),
                    memory_bytes=limits['maximum_memory_bytes'],wall_seconds=limits['maximum_wall_seconds'])
                arguments=['--source-root',str(c.source),'--runtime',str(runtime),'--cache',str(a.cache.resolve(strict=True)),
                    '--data-root',str(c.data),'--root-commit',a.root_commit,'--condition-id',selected,
                    '--capacity-reservation',str(tickets[item.attempt]),'--native-group-ticket','../native-'+str(ordinal)+'.json']
                if a.canonical_phase_pointer is not None:arguments+=['--canonical-phase-pointer',str(a.canonical_phase_pointer.resolve(strict=True))]
                if profile is not None:arguments+=['--registered-supervision-profile',str(profile.resolve(strict=True))]
                if recovering:arguments+=['--prestart-recovery-plan',str(a.prestart_recovery_plan.resolve(strict=True)),
                    '--prestart-recovery-bin-commit',a.prestart_recovery_bin_commit]
                workers.append(dict(case_id=selected,python=str(Path(sys.executable).resolve()),
                    entry=str(Path(__file__).parent/'run_main_axone_case.py' if profile is not None else c.source/(h.SCRIPTS+'run_main_axone_case.py')),
                    arguments=arguments,memory_bytes=5*GIB//4,
                    maximum_processes=8,maximum_wall_seconds=limits['maximum_wall_seconds']+600))
                state['cases'][selected]={'attempt_id':item.attempt,'claim_record':record(claim),
                    'capacity_ticket':record(tickets[item.attempt]),'runtime_directory':str(runtime)}
            write(out/'runtime-copies.json',copies);write(out/'slot-specifications.json',specs);save()
            metadata=[out,registry.directory,*[c.data/'Experiments'/('dispatch-'+x.attempt) for x in contexts.values()],
                *[c.data/'Seals'/x.attempt for x in contexts.values()],*tickets.values()]
            wait_for_group_memory(available_memory,observe_memory('resources_before_workers'))
            state['native_execution_status']='worker_start_pending';save()
            with GroupRun(registry,workers,META,before_workers=lambda r,m:
                (recovery_group if recovering else admission).prepare_tickets(r,m,specs,bindings,c.seal)) as group:
                while True:
                    stop=metadata_guard(case.tree_bytes(metadata),shutil.disk_usage(c.data).free,minimum)
                    report=group.cancel() if stop else group.poll()
                    if report is not None:break
                    time.sleep(.25)
            state.update(group_id=group.manifest['group_id'],all_owned_worker_jobs_closed=report['all_owned_worker_jobs_closed'],
                stop_reason=stop,native_execution_status='workers_closed' if report['all_owned_worker_jobs_closed'] else 'closure_unknown')
            write(out/'group-run.json',report)
            write(out/'group-capture.json',{'directory':str(registry.directory),
                'files':[record(p) for p in sorted(registry.directory.rglob('*')) if p.is_file()]})
            h.need(report['all_workers_completed'] is True and stop is None,'main_native_group_worker_failure_no_retry')
            intervals={};jobs=set()
            for selected,item in contexts.items():
                dispatch=c.data/'Experiments'/('dispatch-'+item.attempt)/'state.json';d=h.read(dispatch)
                h.need(d['complete'] is True and d['native_checks_passed'] is True and d['native_process_closure_verified'] is True,
                    'main_native_group_dispatch_not_complete')
                h.need(not d['quantity_commit']['over_capacity'] and not d['quantity_commit']['exceeded_reservation'],
                    'main_native_group_native_quantity_overrun')
                pointer=c.data/'Seals'/item.attempt/'pointer.archive.json'
                native=case.verified_native(item,pointer,a.root_commit,selected)
                process=h.read(native['gate']/'native-gate/process/result.json')
                h.need(process['all_processes_closed'] is True and process['validity']=='valid' and process['execution']=='completed',
                    'main_native_group_inner_job_not_closed')
                intervals[selected]=[int(process['process_times'][k]) for k in ('creation_filetime','exit_filetime')]
                jobs.add(process['job_name'])
                state['cases'][selected].update(native_pointer=record(pointer),dispatch_state=record(dispatch),
                    native_manifest_sha256=native['pointer']['manifest']['sha256'])
            h.need(len(jobs)==10,'main_native_group_inner_jobs_must_be_distinct')
            h.need(metadata_guard(case.tree_bytes(metadata),shutil.disk_usage(c.data).free,minimum) is None,
                'main_native_group_final_metadata_guard')
            h.need(all(inventory(Path(r['directory']))==r['inventory'] for r in copies.values()),'main_native_group_runtime_changed')
            state.update(analysis_complete=True,native_group_complete=True,native_process_intervals_filetime=intervals,
                all_ten_native_processes_overlapped=max(v[0] for v in intervals.values())<min(v[1] for v in intervals.values()))
    except Exception:state['error']=traceback.format_exc()
    finally:
        if registry_acquired:
            try:registry.__exit__(None,None,None)
            except Exception:
                state.update(analysis_complete=False,native_group_complete=False,host_lock_release_error=traceback.format_exc())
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
    p.add_argument('--canonical-phase-pointer',type=Path)
    p.add_argument('--registered-supervision-profile',type=Path)
    p.add_argument('--prestart-recovery-plan',type=Path);p.add_argument('--prestart-recovery-bin-commit')
    a=p.parse_args();value=run(a)
    print(json.dumps({k:value.get(k) for k in ('analysis_complete','native_group_complete','all_ten_native_processes_overlapped','error')}))
    return 0 if value['native_group_complete'] else 1
if __name__=='__main__':raise SystemExit(main())
