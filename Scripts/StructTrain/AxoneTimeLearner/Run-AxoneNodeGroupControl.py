"""Own exactly ten M4 controls locally, then consolidate closed bytes on .15."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
import hashlib
import os
from pathlib import Path
import shutil
import socket
import sys
import time
import traceback

sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import node_group_control as c


def probe(producer):
    c.need(type(producer)is str and len(producer)==40 and all(v in '0123456789abcdef'for v in producer),'node_group_probe_producer_commit')
    c.environment();data,verify=c.archive();samples=c.two_memory_samples();own=Path(__file__).parent
    rows=[]
    for name in c.PRODUCERS:
        raw=(own/name).read_bytes().replace(b'\r\n',b'\n');rows.append(dict(workspace_path=c.SCRIPTS+name,
            canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest()))
    out=(Path(r'Y:\Nmsdk-AxoneTimeLearner-Exchange\Control')/('node-group-188-capacity-'+producer[:8])).resolve(strict=True)
    result=dict(kind='axone_node_group_capacity_observation',schema_version=1,execution_node=socket.gethostname().upper(),
        producer_root_commit=producer,producer_records=rows,execution_limits=c.LIMITS,samples=samples,
        capacity_available=all(c.enough(s)for s in samples),local_free_bytes=shutil.disk_usage(Path('C:/')).free,
        archive_free_bytes=shutil.disk_usage(data).free,created_utc=datetime.now(timezone.utc).isoformat(),models_executed=False)
    c.write(out/(c.tag()+'.json'),result);print(result)


def consolidate(group):
    tag=c.tag();local=c.local_data(tag);result=c.read(local/'control-result.json')
    c.need(result['all_owned_worker_jobs_closed']is True and result['archive_drive']['released']is True,
        'node_group_closed_inputs_before_consolidation')
    data,verify=c.archive();out=data/'Experiments'/c.group_label(tag);out.mkdir(exist_ok=True)
    copied={}
    for row in group['slots']:
        source=local/'NativeChecks'/row['attempt_id']
        if source.exists():copied[row['case_id']]=c.copy_closed(source,data/'NativeChecks'/row['attempt_id'])
    registry_capture=c.copy_closed(c.registry(),out/'registry')
    producer=out/'producer';producer.mkdir(exist_ok=True);own=Path(__file__).parent
    for name in c.PRODUCERS:
        target=producer/name
        if target.exists():c.need(c.record(target)==c.record(own/name),'node_group_existing_producer_copy_changed')
        else:shutil.copy2(own/name,target)
    final=dict(result,native_copies=copied,registry_capture=registry_capture,producer_capture=c.files(producer))
    if (out/'result.json').exists():c.need(c.read(out/'result.json')==final,'node_group_existing_final_result_changed')
    else:c.write(out/'result.json',final)
    shutil.copy2(local/'runtime-copies.json',out/'runtime-copies.json')
    print(dict(complete=final['complete'],all_owned_worker_jobs_closed=True,cases_copied=len(copied),error=final.get('error')))
    return 0 if final['complete']else 1


def execute(contract_path):
    c.environment();node=socket.gethostname().upper();tag=c.tag();group=c.read(contract_path)
    c.validate_group(group,node);c.producer_files(group);data,verify=c.archive()
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory,prepare_tickets
    from windows_group_reservation import GroupReservation
    from windows_group_coordinator import GroupRun
    inherited_path=Path(r'Y:\Nmsdk-AxoneTimeLearner-Exchange\Control\cpp-metadata-185-03\contract.json').resolve(strict=True)
    c.need(c.record(inherited_path)==group['metadata_contract_record'],'node_group_metadata_binding')
    inherited=c.read(inherited_path);closure=source_closure(c.sdk())
    c.need(closure==inherited['compiled_source_closure'],'node_group_frozen_sdk')
    protocol=c.sdk()/(c.BASE+'protocols/P6-main-axone-evaluation-admission-v4.json')
    c.need(c.record(protocol)['sha256']==inherited['protocol_sha256'],'node_group_frozen_protocol')
    for r in c.read(protocol)['source_records']:
        raw=(c.sdk()/r['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
        c.need(len(raw)==r['canonical_lf_bytes']and hashlib.sha256(raw).hexdigest()==r['canonical_lf_sha256'],
            'node_group_declared_source_changed:'+r['workspace_path'])
    c.reference(data,group['serial_native_pointer']);c.reference(data,group['serial_analysis_pointer'])
    serial=c.read(data/group['serial_analysis_pointer']['archive_relative'])
    c.need(serial['status']['analysis_complete']is True,'node_group_actual_serial_parity')
    local=c.local_data(tag);c.need(not local.exists()and not c.registry().exists(),'node_group_no_execution_retry')
    transport=Path(r'Y:\Nmsdk-AxoneTimeLearner-Exchange\Runtime\2afbe214-01\transport.json').resolve(strict=True)
    c.need(c.record(transport)['sha256']==inherited['runtime_transport_sha256'],'node_group_runtime_transport')
    original=Path(r'C:\Projects\nmsdk-axone-runtimes\2afbe214-01');before=inventory(original)
    c.need(before==c.read(transport)['files'],'node_group_runtime_identity')
    runtime_bytes=sum(r['bytes']for r in before.values())
    c.need(shutil.disk_usage(Path('C:/')).free>=c.LIMITS['minimum_local_free_bytes']+10*runtime_bytes+
        10*c.LIMITS['maximum_primary_bytes']+c.LIMITS['group_metadata_bytes'],'node_group_local_disk_preflight')
    c.need(shutil.disk_usage(data).free>=c.LIMITS['minimum_archive_free_bytes']+
        10*c.LIMITS['reserved_primary_bytes'],'node_group_archive_disk_preflight')
    local.mkdir(parents=True);runtimes={};configurations={}
    exchange=Path(r'Y:\Nmsdk-AxoneTimeLearner-Exchange\Control\node-group-188-01')/tag
    for row in group['slots']:
        case=row['case_id'];config=exchange/(case+'.json');raw=config.read_bytes().replace(b'\r\n',b'\n')
        c.need(len(raw)==row['configuration']['canonical_lf_bytes']and hashlib.sha256(raw).hexdigest()==
            row['configuration']['canonical_lf_sha256'],'node_group_published_slot_changed')
        configurations[case]=config.resolve(strict=True);destination=local/'Runtime'/case
        shutil.copytree(original,destination);c.need(inventory(destination)==before,'node_group_private_runtime_copy_changed')
        runtimes[case]=dict(directory=str(destination),inventory=before)
    c.write(local/'runtime-copies.json',runtimes)
    result=dict(kind='axone_windows_node_group_control_execution',schema_version=1,execution_profile=c.PROFILE,
        execution_node=node,compiled_root_commit=c.ROOT,producer_root_commit=group['producer_root_commit'],
        complete=False,analysis_complete=False,classification_evaluated=False,scientific_matrix_executed=False,
        all_owned_worker_jobs_closed=False,independent_group_audit_complete=False,contract=c.record(contract_path),
        contract_document=group,local_staging_is_archive_authority=False,local_staging_root=str(local),cases={})
    group_run=None;run=None;mapping=None
    try:
        deadline=time.monotonic()+900;samples=c.two_memory_samples()
        while not all(c.enough(s)for s in samples):
            c.need(time.monotonic()<deadline,'node_group_memory_wait_expired');time.sleep(2);samples=c.two_memory_samples()
        c.write(local/'memory-before-start.json',samples)
        reservation=GroupReservation.create(c.registry(),Path(r'C:\Projects\nmsdk-axone-control\node-group-worker.lock'),
            disk_capacity_bytes=c.LIMITS['group_metadata_bytes'],memory_capacity_bytes=c.LIMITS['aggregate_memory_bytes'],
            coordinator_memory_bytes=c.LIMITS['coordinator_memory_bytes'],minimum_free_memory_bytes=c.LIMITS['minimum_free_memory_bytes'],
            minimum_free_disk_bytes=c.LIMITS['minimum_local_free_bytes'],maximum_workers=10,
            local_control_root=Path(r'C:\Projects\nmsdk-axone-control'))
        entry=Path(__file__).parent/'Run-AxoneNodeGroupSlot.py';workers=[];specifications={}
        for i,row in enumerate(group['slots']):
            case=row['case_id'];runtime=local/'Runtime'/case;output=local/'NativeChecks'/row['attempt_id']
            workers.append(dict(case_id=case,python=str(Path(sys.executable).resolve()),entry=str(entry.resolve()),
                arguments=['--group-contract',str(contract_path),'--configuration',str(configurations[case]),
                    '--native-group-ticket','../native-'+str(i)+'.json'],memory_bytes=c.LIMITS['worker_memory_bytes'],
                maximum_processes=8,maximum_wall_seconds=c.LIMITS['worker_wall_seconds']))
            specifications[case]=dict(source_root=str(c.sdk()),source_root_commit=c.ROOT,data_root=str(local),archive_id=c.ARCHIVE,
                runtime=str(runtime),protocol=str(c.sdk()/(c.BASE+'protocols/P5-local-m4-observer-control-v3.json')),
                test_id=c.TEST,output=str(output),memory_bytes=c.LIMITS['native_memory_bytes'],wall_seconds=c.LIMITS['native_wall_seconds'])
        from node_archive_drive import archive_drive
        with archive_drive(data,verify)as mapping:
            with reservation:
                with GroupRun(reservation,workers,c.LIMITS['group_metadata_bytes'],before_workers=lambda r,m:
                    prepare_tickets(r,m,specifications))as run:
                    barrier=time.monotonic()+c.LIMITS['barrier_wall_seconds']
                    while not all((run.directory/('ready-'+w['case_id']+'.json')).exists()for w in run.manifest['workers']):
                        c.need(time.monotonic()<barrier,'node_group_coordinator_barrier_timeout')
                        run.poll();c.need(not run.results,'node_group_worker_stopped_before_release');time.sleep(.05)
                    ready={w['case_id']:c.record(run.directory/('ready-'+w['case_id']+'.json'))for w in run.manifest['workers']}
                    c.write(run.directory/'release.json',dict(kind='axone_node_group_release',group_id=run.manifest['group_id'],
                        case_ids=[w['case_id']for w in run.manifest['workers']],ready_records=ready))
                    group_run=run.wait()
                result.update(group_id=run.manifest['group_id'],group_result=group_run,
                    all_owned_worker_jobs_closed=group_run['all_owned_worker_jobs_closed'])
        result['archive_drive']=mapping
        for row in group['slots']:
            path=local/'NativeChecks'/row['attempt_id']/'result.json';result['cases'][row['case_id']]=c.read(path)
        c.need(group_run['all_workers_completed']is True and mapping['released']is True and
            all(v['native_checks_passed']is True for v in result['cases'].values()),'node_group_control_not_complete')
        c.need(source_closure(c.sdk())==closure and inventory(original)==before and
            all(inventory(Path(v['directory']))==before for v in runtimes.values()),'node_group_inputs_changed_after_execution')
        result['complete']=True
    except Exception:
        result['error']=traceback.format_exc()
        if run is not None and run.finished:
            group_run=run.result;result.update(group_id=run.manifest['group_id'],group_result=group_run)
        if group_run is not None:result['all_owned_worker_jobs_closed']=group_run['all_owned_worker_jobs_closed']
        if mapping is not None:result['archive_drive']=mapping
    c.write(local/'control-result.json',result)
    if result['all_owned_worker_jobs_closed']is True and result.get('archive_drive',{}).get('released')is True:return consolidate(group)
    print(result);return 1


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--contract',type=Path);p.add_argument('--consolidate-only',action='store_true')
    p.add_argument('--capacity-probe',action='store_true');p.add_argument('--producer-root');a=p.parse_args()
    if a.capacity_probe:
        c.need(a.contract is None and not a.consolidate_only and a.producer_root is not None,'node_group_probe_scope')
        probe(a.producer_root);return 0
    c.need(a.contract is not None and a.producer_root is None,'node_group_contract_required');contract=a.contract.resolve(strict=True)
    if a.consolidate_only:
        c.environment();group=c.read(contract);c.validate_group(group,socket.gethostname().upper());c.producer_files(group);return consolidate(group)
    return execute(contract)


if __name__=='__main__':raise SystemExit(main())
