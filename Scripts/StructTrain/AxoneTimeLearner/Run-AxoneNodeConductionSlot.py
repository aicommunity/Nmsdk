"""One original P1 condition in its live owned peer group; no automatic retry."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import shutil
import socket
import sys
import time
import traceback

sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
import node_conduction_execution as x
import node_conduction_admission as admission_module


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('dispatch','binding','native-group-ticket'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();c=x.common;c.environment();data,verify=c.archive()
    group=x.read(a.dispatch);x.validate_group(group)
    body=x.read(a.binding);case=body['case_id'];row=next(r for r in group['slots'] if r['case_id']==case)
    config,body=x.scientific_binding(data,a.binding,group=group,case_id=case,attempt_id=row['attempt_id'])
    source=c.sdk();local=x.local(group);runtime=local/'Runtime'/case;output=local/'NativeChecks'/row['attempt_id']
    x.need(not output.exists() and Path(r'E:\Nmsdk-AxoneTimeLearner-Data').resolve(strict=True)==data,
        'node_p1_fresh_output_and_owned_archive_alias')
    output.mkdir(parents=True)
    result=dict(kind='axone_windows_node_conduction_native_gate',schema_version=1,execution_scope=x.SCOPE,
        execution_node=socket.gethostname().upper(),compiled_root_commit=x.ROOT,
        producer_root_commit=group['producer_root_commit'],complete=False,native_checks_passed=False,
        expected_cases=1,selected_test_id=config['selected_test_id'],models_requested=True,models_executed=None,
        scientific_matrix_execution_requested=True,learning_performed=False,classification_evaluated=False,
        scientific_verdict=None,case_id=case,attempt_id=row['attempt_id'])
    try:
        metadata=Path(r'Y:\Nmsdk-AxoneTimeLearner-Exchange\Control\cpp-metadata-185-03\contract.json').resolve(strict=True)
        x.need(x.record(metadata)==group['metadata_contract_record'],'node_p1_metadata_contract_changed')
        inherited=x.read(metadata)
        from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
        from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
        from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory
        from Scripts.StructTrain.AxoneTimeLearner.native_input_bundle import create,verify as verify_bundle
        closure=source_closure(source);backend=file_record(source/'Scripts/StructTrain/TimeLearner/windows_process.py')
        x.need(closure==inherited['compiled_source_closure'] and backend['sha256']==inherited['build_flags']['windows_backend_sha256'],
            'node_p1_frozen_source_and_backend')
        before=inventory(runtime)
        transport=Path(r'Y:\Nmsdk-AxoneTimeLearner-Exchange\Runtime\2afbe214-01\transport.json').resolve(strict=True)
        x.need(x.record(transport)['sha256']==inherited['runtime_transport_sha256'] and before==x.read(transport)['files'],
            'node_p1_runtime_differs_from_qualified_bytes')
        ticket=a.native_group_ticket.resolve(strict=True)
        def admitted():return admission_module.admit(ticket,group=group,data=data,source_root=source,source_root_commit=x.ROOT,
            data_root=local,archive_id=x.ARCHIVE,runtime=runtime,protocol=source/x.PROTOCOL,
            selected_test_id=config['selected_test_id'],output=output,memory_bytes=x.LIMITS['native_memory_bytes'],
            wall_seconds=x.LIMITS['native_wall_seconds'])
        initial=admitted();x.write(output/'native-group-admission-before.json',initial)
        copied=output/'admission-inputs';copied.mkdir()
        for r in initial['external_data_inputs']:
            path=Path(r['path']);x.need(x.record(path)=={k:r[k] for k in ('bytes','sha256')},'node_p1_admission_input_changed')
            shutil.copy2(path,copied/(r['name']+'.json'))
        directory=ticket.parent
        x.write(directory/('ready-'+case+'.json'),dict(kind='axone_node_p1_ready',group_id=initial['group_id'],case_id=case,
            worker_binding=initial['worker_binding'],admission=x.record(output/'native-group-admission-before.json')))
        deadline=time.monotonic()+x.LIMITS['barrier_wall_seconds']
        while not (directory/'release.json').exists():
            x.need(time.monotonic()<deadline,'node_p1_start_barrier_timeout');time.sleep(.05)
        release=x.read(directory/'release.json')
        x.need(release['kind']=='axone_node_p1_release' and release['group_id']==initial['group_id'] and
            release['case_ids']==[r['case_id'] for r in group['slots']] and admitted()==initial,'node_p1_release_binding_changed')
        shutil.copy2(directory/'release.json',output/'group-release.json')
        source_git=file_record(Path(r'C:\Program Files\Git\cmd\git.exe'))
        compiler_transport=Path(r'Y:\Nmsdk-AxoneTimeLearner-Exchange\Tools\compiler-2afbe214-01\transport.json').resolve(strict=True)
        x.need(x.record(compiler_transport)['sha256']==inherited['compiler_transport_sha256'],'node_p1_compiler_origin')
        compiler=Path(r'C:\Projects\nmsdk-axone-tools\compiler-reference-2afbe214\cl.exe');origin=x.read(compiler_transport)['compiler_origin']
        x.need(x.record(compiler)['sha256']==origin['sha256'],'node_p1_compiler_reference_bytes')
        manifest=dict(schema_version=2,windows_source_root=str(source),source_closure=closure,
            executable=file_record(runtime/'Test_PulseLib_StorageComponents.exe'),app_ini=file_record(runtime/'NeuroModelerConsole.ini'),
            compiler=file_record(compiler),compiler_origin=origin,compiler_executed_on_this_node=False,compiled_on='AQUA3060',
            execution_node=group['execution_node'],build_flags=dict(inherited['build_flags'],role=x.SCOPE),
            compiled_origin_build_flags=inherited['build_flags'],execution_profile=x.SCOPE,
            resolved_libraries=[file_record(runtime/name) for name in before if name.lower().endswith('.dll')],loaded_process_files=None,
            windows_backend=backend,source_git=source_git,loader_environment=dict(PATH=';'.join((str(runtime),
                str(Path(source_git['path']).parent),r'C:\Windows\System32')),QT_PLUGIN_PATH=None,QT_QPA_PLATFORM='offscreen'))
        manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
        x.write(output/'runtime.json',manifest);x.write(output/'runtime-files-before.json',before)
        x.write(output/'archive-authority.json',dict(authoritative_root=r'E:\Nmsdk-AxoneTimeLearner-Data',
            resolved_shared_root=str(data),local_staging_root=str(local),local_staging_is_archive_authority=False,
            execution_node=group['execution_node']))
        shutil.copy2(source/x.PROTOCOL,output/'compiled-source-protocol.json');shutil.copy2(a.binding,output/'scientific-binding.json')
        x.write(output/'source-protocol.json',dict(kind='axone_node_conduction_execution_contract',schema_version=1,
            protocol_id='P1-node-envelope-v1',expected_test_ids=[config['selected_test_id']],execution_profile=x.SCOPE,
            compiled_root_commit=x.ROOT,producer_root_commit=group['producer_root_commit'],producer_records=group['producer_records'],
            compiled_source_protocol=dict(workspace_path=x.PROTOCOL,**x.record(source/x.PROTOCOL)),
            published_binding_runtime_authorized=False,central_dispatch_attached=True,
            learning_allowed=False,classification_evaluated=False))
        inputs=[dict(name='central_slot_binding',path=str(a.binding.resolve(strict=True)),**x.record(a.binding)),
            dict(name='p1_dispatch',path=str(a.dispatch.resolve(strict=True)),**x.record(a.dispatch)),
            dict(name='p1_configuration',path=str(x.reference(data,body['configuration'])),**{k:body['configuration'][k] for k in ('bytes','sha256')})]
        inputs+=initial['external_data_inputs']
        # One bundle preserves all exact admission inputs within the gate's role limit.
        bundle=output/'external-inputs.bundle.json';packed=create(inputs,bundle)
        x.write(output/'input-bundle-before.json',verify_bundle(bundle,expected_rows=inputs))
        specification=dict(kind='timelearner_native_test_gate',schema_version=8,runtime_manifest=str(output/'runtime.json'),
            source_root=str(source),expected_test_ids=[config['selected_test_id']],maximum_wall_seconds=x.LIMITS['native_wall_seconds'],
            asan_options='',cooperative_runtime_capture=True,process_limits=dict(memory_bytes=x.LIMITS['native_memory_bytes'],maximum_processes=8),
            worker_lock=initial['slot_lock'],artifact_directories={},data_inputs=[packed])
        x.write(output/'gate-specification.json',specification);cancel=output/'resource-cancel.json';last_scan=None
        def monitor(sample):
            nonlocal last_scan
            now=time.monotonic()
            if last_scan is not None and now-last_scan<1:return
            last_scan=now;primary,logs=c.output_bytes(output);reason=None
            if primary>=x.LIMITS['maximum_primary_bytes']-2*1024**2:reason='node_p1_primary_threshold'
            elif logs>=x.LIMITS['maximum_log_bytes']-1024**2:reason='node_p1_log_threshold'
            elif shutil.disk_usage(local).free<x.LIMITS['minimum_local_free_bytes']:reason='node_p1_local_disk_threshold'
            if reason and not cancel.exists():x.write(cancel,dict(reason=reason,observation=sample))
        receipt=data/row['start_receipt_relative'];x.need(not receipt.exists(),'node_p1_primary_already_started_no_retry')
        x.write(receipt,dict(kind='axone_node_p1_start_receipt',case_id=case,attempt_id=row['attempt_id'],
            dispatch=x.record(a.dispatch),binding=x.record(a.binding),execution_node=group['execution_node']))
        gate=run_native_gate(output/'gate-specification.json',output/'native-gate',monitor=monitor,cancel_file=cancel)
        final=admitted();x.write(output/'native-group-admission-after.json',final)
        x.need(final==initial,'node_p1_live_admission_changed')
        x.write(output/'input-bundle-after.json',verify_bundle(bundle,expected_rows=inputs))
        x.need(inventory(runtime)==before and source_closure(source)==closure,'node_p1_inputs_changed_after_execution')
        x.producer_files(group);x.write(output/'runtime-files-after.json',inventory(runtime))
        process=x.read(output/'native-gate/process/result.json');passed=gate.get('validity')=='valid' and gate.get('assertion_status')=='passed'
        result.update(complete=True,gate=gate,native_checks_passed=passed,runtime_fingerprint=manifest['runtime_fingerprint'],
            models_executed=True if passed else(False if process['child_resumed'] is False else None))
    except Exception:result['error']=traceback.format_exc()
    x.write(output/'result.json',result);print(json.dumps(result));return 0 if result['native_checks_passed'] else 1


if __name__=='__main__':raise SystemExit(main())
