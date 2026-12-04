"""Run one published P1 group on its assigned peer, then consolidate closed bytes."""
from __future__ import annotations
import argparse
from pathlib import Path
import shutil
import sys
import time
import traceback

sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
import node_conduction_execution as x
import node_conduction_admission as admission


def consolidate(group):
    c=x.common;data,_=c.archive();local=x.local(group);result=x.read(local/'execution-result.json')
    x.need(result['all_owned_worker_jobs_closed'] is True and result['archive_drive']['released'] is True,
        'node_p1_consolidation_requires_closed_jobs_and_mapping')
    out=data/'Experiments'/x.group_label(group);out.mkdir(exist_ok=True);copies={}
    for row in group['slots']:
        source=local/'NativeChecks'/row['attempt_id']
        if source.exists():copies[row['case_id']]=c.copy_closed(source,data/'NativeChecks'/row['attempt_id'])
    capture=c.copy_closed(x.registry(group),out/'registry');producer=out/'producer';producer.mkdir(exist_ok=True)
    for name in x.PRODUCERS:
        source=Path(__file__).parent/name;target=producer/name
        if target.exists():x.need(x.record(target)==x.record(source),'node_p1_existing_producer_copy_changed')
        else:shutil.copy2(source,target)
    final=dict(result,native_copies=copies,registry_capture=capture,producer_capture=c.files(producer))
    if (out/'result.json').exists():x.need(x.read(out/'result.json')==final,'node_p1_existing_group_copy_changed')
    else:x.write(out/'result.json',final)
    for name in ('runtime-copies.json','memory-before-start.json'):
        source=local/name;target=out/name
        if target.exists():x.need(x.record(target)==x.record(source),'node_p1_existing_metadata_copy_changed')
        else:shutil.copy2(source,target)
    print(dict(complete=final['complete'],all_owned_worker_jobs_closed=True,cases_copied=len(copies),error=final.get('error')))
    return 0 if final['complete'] else 1


def execute(path):
    c=x.common;c.environment();group=x.read(path);x.validate_group(group);data,verify=c.archive()
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory
    from windows_group_reservation import GroupReservation
    from windows_group_coordinator import GroupRun
    from node_archive_drive import archive_drive
    inherited_path=Path(r'Y:\Nmsdk-AxoneTimeLearner-Exchange\Control\cpp-metadata-185-03\contract.json').resolve(strict=True)
    x.need(x.record(inherited_path)==group['metadata_contract_record'],'node_p1_group_metadata_binding')
    closure=source_closure(c.sdk());x.need(closure==x.read(inherited_path)['compiled_source_closure'],'node_p1_group_frozen_sdk')
    local=x.local(group);x.need(not local.exists() and not x.registry(group).exists(),'node_p1_group_no_native_retry')
    original=Path(r'C:\Projects\nmsdk-axone-runtimes\2afbe214-01');before=inventory(original)
    transport=Path(r'Y:\Nmsdk-AxoneTimeLearner-Exchange\Runtime\2afbe214-01\transport.json').resolve(strict=True)
    x.need(x.record(transport)['sha256']==x.read(inherited_path)['runtime_transport_sha256'] and
        before==x.read(transport)['files'],'node_p1_group_runtime_transport')
    count=len(group['slots']);runtime_bytes=count*sum(r['bytes'] for r in before.values())
    x.need(shutil.disk_usage(Path('C:/')).free>=x.LIMITS['minimum_local_free_bytes']+runtime_bytes+
        count*x.LIMITS['maximum_primary_bytes']+x.LIMITS['group_metadata_bytes'],'node_p1_group_local_disk_preflight')
    x.need(shutil.disk_usage(data).free>=x.LIMITS['minimum_archive_free_bytes']+count*x.LIMITS['reserved_primary_bytes'],
        'node_p1_group_archive_disk_preflight')
    local.mkdir(parents=True);runtimes={};bindings={};specs={};workers=[]
    for i,row in enumerate(group['slots']):
        case=row['case_id'];binding=x.reference(data,row['scientific_binding']);config,_=x.scientific_binding(data,binding,
            group=group,case_id=case,attempt_id=row['attempt_id']);bindings[case]=x.read(binding)
        runtime=local/'Runtime'/case;shutil.copytree(original,runtime)
        x.need(inventory(runtime)==before,'node_p1_private_runtime_copy_changed');runtimes[case]=dict(directory=str(runtime),inventory=before)
        workers.append(dict(case_id=case,python=str(Path(sys.executable).resolve()),
            entry=str((Path(__file__).parent/'Run-AxoneNodeConductionSlot.py').resolve()),
            arguments=['--dispatch',str(path),'--binding',str(binding),'--native-group-ticket','../native-'+str(i)+'.json'],
            memory_bytes=x.LIMITS['worker_memory_bytes'],maximum_processes=8,maximum_wall_seconds=x.LIMITS['worker_wall_seconds']))
        specs[case]=dict(source_root=str(c.sdk()),source_root_commit=x.ROOT,data_root=str(local),archive_id=x.ARCHIVE,
            runtime=str(runtime),protocol=str(c.sdk()/x.PROTOCOL),test_id=config['selected_test_id'],
            output=str(local/'NativeChecks'/row['attempt_id']),memory_bytes=x.LIMITS['native_memory_bytes'],wall_seconds=x.LIMITS['native_wall_seconds'])
    x.write(local/'runtime-copies.json',runtimes)
    result=dict(kind='axone_node_conduction_group_execution',schema_version=1,execution_profile=x.SCOPE,
        execution_node=group['execution_node'],compiled_root_commit=x.ROOT,producer_root_commit=group['producer_root_commit'],
        complete=False,analysis_complete=False,classification_evaluated=False,learning_performed=False,
        all_owned_worker_jobs_closed=False,independent_conduction_analysis_complete=False,
        dispatch=x.record(path),dispatch_document=group,local_staging_is_archive_authority=False,
        local_staging_root=str(local),cases={})
    run=None;closed=None;mapping=None
    try:
        deadline=time.monotonic()+900;samples=c.two_memory_samples()
        while not all(s['available_physical_bytes']>=x.LIMITS['aggregate_memory_bytes']+x.LIMITS['minimum_free_memory_bytes'] for s in samples):
            x.need(time.monotonic()<deadline,'node_p1_memory_wait_expired');time.sleep(2);samples=c.two_memory_samples()
        x.write(local/'memory-before-start.json',samples)
        reservation=GroupReservation.create(x.registry(group),Path(r'C:\Projects\nmsdk-axone-control\node-group-worker.lock'),
            disk_capacity_bytes=x.LIMITS['group_metadata_bytes'],memory_capacity_bytes=x.LIMITS['aggregate_memory_bytes'],
            coordinator_memory_bytes=x.LIMITS['coordinator_memory_bytes'],minimum_free_memory_bytes=x.LIMITS['minimum_free_memory_bytes'],
            minimum_free_disk_bytes=x.LIMITS['minimum_local_free_bytes'],maximum_workers=10,
            local_control_root=Path(r'C:\Projects\nmsdk-axone-control'))
        with archive_drive(data,verify) as mapping:
            with reservation:
                with GroupRun(reservation,workers,x.LIMITS['group_metadata_bytes'],before_workers=lambda r,m:
                    admission.prepare(r,m,specs,bindings,group,data)) as run:
                    deadline=time.monotonic()+x.LIMITS['barrier_wall_seconds']
                    while not all((run.directory/('ready-'+w['case_id']+'.json')).exists() for w in run.manifest['workers']):
                        x.need(time.monotonic()<deadline,'node_p1_group_barrier_timeout')
                        run.poll();x.need(not run.results,'node_p1_worker_closed_before_release');time.sleep(.05)
                    ready={w['case_id']:x.record(run.directory/('ready-'+w['case_id']+'.json')) for w in run.manifest['workers']}
                    x.write(run.directory/'release.json',dict(kind='axone_node_p1_release',group_id=run.manifest['group_id'],
                        case_ids=[w['case_id'] for w in run.manifest['workers']],ready_records=ready))
                    while True:
                        closed=run.poll()
                        if closed is not None:break
                        if shutil.disk_usage(data).free<x.LIMITS['minimum_archive_free_bytes']:
                            closed=run.cancel();result['archive_disk_stop']=True;break
                        time.sleep(.25)
                result.update(group_id=run.manifest['group_id'],group_result=closed,all_owned_worker_jobs_closed=closed['all_owned_worker_jobs_closed'])
        result['archive_drive']=mapping
        for row in group['slots']:
            p=local/'NativeChecks'/row['attempt_id']/'result.json'
            result['cases'][row['case_id']]=x.read(p) if p.exists() else dict(native_checks_passed=False,result_missing=True)
        x.need(closed['all_workers_completed'] is True and mapping['released'] is True and not result.get('archive_disk_stop') and
            all(v['native_checks_passed'] is True for v in result['cases'].values()),'node_p1_group_incomplete')
        x.need(source_closure(c.sdk())==closure and inventory(original)==before and
            all(inventory(Path(v['directory']))==before for v in runtimes.values()),'node_p1_inputs_changed_after_group')
        x.producer_files(group);result['complete']=True
    except Exception:
        result['error']=traceback.format_exc()
        if run is not None and run.finished:closed=run.result;result.update(group_id=run.manifest['group_id'],group_result=closed)
        if closed is not None:result['all_owned_worker_jobs_closed']=closed['all_owned_worker_jobs_closed']
        if mapping is not None:result['archive_drive']=mapping
    x.write(local/'execution-result.json',result)
    if result['all_owned_worker_jobs_closed'] is True and result.get('archive_drive',{}).get('released') is True:return consolidate(group)
    print(result);return 1


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--dispatch',type=Path,required=True)
    p.add_argument('--consolidate-only',action='store_true');a=p.parse_args();path=a.dispatch.resolve(strict=True)
    if a.consolidate_only:
        x.common.environment();group=x.read(path);x.validate_group(group);return consolidate(group)
    return execute(path)


if __name__=='__main__':raise SystemExit(main())
