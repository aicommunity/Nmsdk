"""One fixed M4 qualification case in a live, centrally admitted peer group."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import socket
import sys
import time
import traceback

sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import node_group_control as c


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('group-contract','configuration','native-group-ticket'):p.add_argument('--'+name,required=True,type=Path)
    a=p.parse_args();c.environment();node=socket.gethostname().upper();tag=c.tag()
    group=c.read(a.group_contract);c.validate_group(group,node);c.producer_files(group)
    configuration=a.configuration.resolve(strict=True);config=c.read(configuration);case=config['case_id']
    rows=[r for r in group['slots']if r['case_id']==case];c.need(len(rows)==1,'node_group_slot_is_declared')
    expected=rows[0]['configuration'];raw=configuration.read_bytes().replace(b'\r\n',b'\n')
    c.need(len(raw)==expected['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest()==expected['canonical_lf_sha256'],
        'node_group_slot_config_changed')
    c.need(config['kind']=='axone_windows_node_group_slot_contract' and config['execution_node']==node and
        config['compiled_root_commit']==c.ROOT and config['producer_root_commit']==group['producer_root_commit'] and
        config['execution_profile']==c.PROFILE and config['attempt_id']==rows[0]['attempt_id'],'node_group_slot_scope')
    data,verify=c.archive();c.need(Path(r'E:\Nmsdk-AxoneTimeLearner-Data').resolve(strict=True)==data,'node_group_owned_E_alias')
    primary=c.reference(data,config['primary_claim']);claim=c.read(primary)
    ticket=c.read(c.reference(data,config['capacity_ticket']))
    c.need(claim['kind']=='axone_windows_node_group_primary_claim' and claim['case_id']==case and
        claim['execution_node']==node and claim['attempt_id']==config['attempt_id'] and claim['execution_profile']==c.PROFILE and
        claim['producer_root_commit']==group['producer_root_commit'],'node_group_primary_identity')
    c.need(ticket['kind']=='axone_main_disk_reservation' and ticket['attempt_id']==config['attempt_id'] and
        ticket['case_id']=='node_group_'+tag+'_'+case and
        ticket['root_commit']==group['producer_root_commit'] and ticket['reserved_bytes']==c.LIMITS['reserved_primary_bytes'] and
        ticket['purpose']=='native' and ticket['storage_id']==c.ARCHIVE and ticket['volume_serial']=='CC129017',
        'node_group_central_capacity_ticket')
    metadata_contract=Path(r'Y:\Nmsdk-AxoneTimeLearner-Exchange\Control\cpp-metadata-185-03\contract.json').resolve(strict=True)
    c.need(c.record(metadata_contract)==group['metadata_contract_record'],'node_group_metadata_contract_changed')
    inherited=c.read(metadata_contract)
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
    from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
    from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory,admit
    source=c.sdk();closure=source_closure(source);c.need(closure==inherited['compiled_source_closure'],'node_group_slot_source_closure')
    backend=file_record(source/'Scripts/StructTrain/TimeLearner/windows_process.py')
    c.need(backend['sha256']==inherited['build_flags']['windows_backend_sha256'],'node_group_slot_backend')
    local=c.local_data(tag);runtime=local/'Runtime'/case;output=local/'NativeChecks'/config['attempt_id']
    c.need(not output.exists(),'node_group_slot_no_model_retry');output.mkdir(parents=True)
    result=dict(kind='axone_windows_node_control_native_gate',schema_version=1,execution_scope=c.PROFILE,execution_node=node,
        compiled_root_commit=c.ROOT,producer_root_commit=group['producer_root_commit'],complete=False,native_checks_passed=False,
        expected_cases=1,selected_test_id=c.TEST,models_requested=True,models_executed=None,scientific_matrix_executed=False,
        scientific_verdict=None,case_id=case)
    try:
        c.write(primary.with_suffix('.started.json'),dict(kind='axone_node_group_start_receipt',execution_node=node,
            attempt_id=config['attempt_id'],configuration=c.record(configuration)))
        before=inventory(runtime);transport_path=Path(r'Y:\Nmsdk-AxoneTimeLearner-Exchange\Runtime\2afbe214-01\transport.json').resolve(strict=True)
        c.need(c.record(transport_path)['sha256']==inherited['runtime_transport_sha256'] and
            before==c.read(transport_path)['files'],'node_group_slot_frozen_runtime')
        protocol=source/(c.BASE+'protocols/P5-local-m4-observer-control-v3.json')
        native_ticket=a.native_group_ticket.resolve(strict=True)
        def admission():return admit(native_ticket,source_root=source,source_root_commit=c.ROOT,data_root=local,
            archive_id=c.ARCHIVE,runtime=runtime,protocol=protocol,selected_test_id=c.TEST,output=output,
            memory_bytes=c.LIMITS['native_memory_bytes'],wall_seconds=c.LIMITS['native_wall_seconds'])
        admitted=admission();c.need(admitted['case_id']==case,'node_group_wrong_live_slot')
        c.write(output/'native-group-admission-before.json',admitted)
        inputs=output/'admission-inputs';inputs.mkdir()
        for r in admitted['external_data_inputs']:
            path=Path(r['path']);c.need(c.record(path)=={k:r[k]for k in ('bytes','sha256')},'node_group_admission_input_changed')
            shutil.copy2(path,inputs/(r['name']+'.json'))
        group_directory=native_ticket.parent
        ready=dict(kind='axone_node_group_ready',group_id=admitted['group_id'],case_id=case,
            worker_binding=admitted['worker_binding'],admission=c.record(output/'native-group-admission-before.json'))
        c.write(group_directory/('ready-'+case+'.json'),ready);deadline=time.monotonic()+c.LIMITS['barrier_wall_seconds']
        while not (group_directory/'release.json').exists():
            c.need(time.monotonic()<deadline,'node_group_start_barrier_timeout');time.sleep(.05)
        release=c.read(group_directory/'release.json')
        c.need(release['kind']=='axone_node_group_release' and release['group_id']==admitted['group_id'] and
            release['case_ids']==['p'+str(i).zfill(2)for i in range(10)] and admission()==admitted,'node_group_barrier_or_live_binding_changed')
        shutil.copy2(group_directory/'release.json',output/'group-release.json')
        source_git=file_record(Path(r'C:\Program Files\Git\cmd\git.exe'))
        compiler_transport=Path(r'Y:\Nmsdk-AxoneTimeLearner-Exchange\Tools\compiler-2afbe214-01\transport.json').resolve(strict=True)
        c.need(c.record(compiler_transport)['sha256']==inherited['compiler_transport_sha256'],'node_group_compiler_origin')
        compiler=Path(r'C:\Projects\nmsdk-axone-tools\compiler-reference-2afbe214\cl.exe');origin=c.read(compiler_transport)['compiler_origin']
        c.need(c.record(compiler)['sha256']==origin['sha256'],'node_group_compiler_reference')
        flags=dict(inherited['build_flags'],role='axone_node_parallel_m4_control')
        manifest=dict(schema_version=2,windows_source_root=str(source),source_closure=closure,executable=file_record(runtime/'Test_PulseLib_StorageComponents.exe'),
            app_ini=file_record(runtime/'NeuroModelerConsole.ini'),compiler=file_record(compiler),compiler_origin=origin,
            compiler_executed_on_this_node=False,compiled_on='AQUA3060',execution_node=node,build_flags=flags,
            compiled_origin_build_flags=inherited['build_flags'],execution_profile=c.PROFILE,
            resolved_libraries=[file_record(runtime/name)for name in before if name.lower().endswith('.dll')],loaded_process_files=None,
            windows_backend=backend,source_git=source_git,loader_environment=dict(PATH=';'.join((str(runtime),
                str(Path(source_git['path']).parent),r'C:\Windows\System32')),QT_PLUGIN_PATH=None,QT_QPA_PLATFORM='offscreen'))
        manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
        c.write(output/'runtime.json',manifest);c.write(output/'runtime-files-before.json',before)
        c.write(output/'archive-authority.json',dict(authoritative_root=r'E:\Nmsdk-AxoneTimeLearner-Data',
            resolved_shared_root=str(data),local_staging_root=str(local),local_staging_is_archive_authority=False,execution_node=node))
        c.write(output/'source-protocol.json',dict(kind='axone_local_m4_observer_control_contract',schema_version=1,
            protocol_id='P5-local-m4-observer-control-v3',expected_test_ids=[c.TEST],execution_profile=c.PROFILE,
            compiled_root_commit=c.ROOT,producer_root_commit=group['producer_root_commit']))
        shutil.copy2(configuration,output/'contract.json')
        specification=dict(kind='timelearner_native_test_gate',schema_version=7,runtime_manifest=str(output/'runtime.json'),source_root=str(source),
            expected_test_ids=[c.TEST],maximum_wall_seconds=c.LIMITS['native_wall_seconds'],asan_options='',cooperative_runtime_capture=True,
            process_limits=dict(memory_bytes=c.LIMITS['native_memory_bytes'],maximum_processes=8),worker_lock=admitted['slot_lock'],artifact_directories={})
        c.write(output/'gate-specification.json',specification);cancel=output/'resource-cancel.json'
        def monitor(state):
            primary_bytes,logs=c.output_bytes(output);reason=None
            if primary_bytes>=c.LIMITS['maximum_primary_bytes']-2*c.MIB:reason='node_group_primary_threshold'
            elif logs>=c.LIMITS['maximum_log_bytes']-c.MIB:reason='node_group_log_threshold'
            elif shutil.disk_usage(local).free<c.LIMITS['minimum_local_free_bytes']:reason='node_group_local_disk_threshold'
            if reason and not cancel.exists():c.write(cancel,dict(reason=reason,observation=state))
        gate=run_native_gate(output/'gate-specification.json',output/'native-gate',monitor=monitor,cancel_file=cancel)
        after=admission();c.write(output/'native-group-admission-after.json',after);c.need(after==admitted,'node_group_live_admission_changed')
        c.need(inventory(runtime)==before and source_closure(source)==closure,'node_group_slot_inputs_changed')
        c.write(output/'runtime-files-after.json',inventory(runtime));process=c.read(output/'native-gate/process/result.json')
        passed=gate.get('validity')=='valid' and gate.get('assertion_status')=='passed'
        result.update(complete=True,gate=gate,native_checks_passed=passed,runtime_fingerprint=manifest['runtime_fingerprint'],
            models_executed=True if passed else(False if process['child_resumed'] is False else None))
    except Exception:result['error']=traceback.format_exc()
    c.write(output/'result.json',result);print(json.dumps(result));return 0 if result['native_checks_passed'] else 1


if __name__=='__main__':raise SystemExit(main())
