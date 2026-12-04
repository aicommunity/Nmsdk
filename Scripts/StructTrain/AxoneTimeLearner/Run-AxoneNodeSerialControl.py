"""Execute one centrally reserved, immutable physical control, never a matrix case."""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import sys
import traceback

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import node_serial_control as control


def read(path):return json.loads(Path(path).read_bytes())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path,value):
    with Path(path).open('x',encoding='utf-8',newline='\n')as stream:
        json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n');stream.flush();os.fsync(stream.fileno())


def run(a):
    node=socket.gethostname().upper();contract_path=a.contract.resolve(strict=True);contract=read(contract_path)
    control.validate(contract,node)
    need=control.need
    need(os.name=='nt' and sys.version_info[:3]==(3,13,17) and
        Path(sys.base_prefix).resolve()==Path(r'C:\Projects\nmsdk-axone-tools\python313-3.13.17').resolve(),
        'node_control_private_python_required')
    own=Path(__file__).resolve().parent
    for record in contract['producer_records']:
        path=own/Path(record['workspace_path']).name;raw=path.read_bytes().replace(b'\r\n',b'\n')
        need(len(raw)==record['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest()==record['canonical_lf_sha256'],
            'node_control_producer_changed:'+path.name)
    spec=importlib.util.spec_from_file_location('node_control_metadata',own/'Run-AxoneMetadataWorker.py')
    metadata=importlib.util.module_from_spec(spec);spec.loader.exec_module(metadata)
    data=Path(r'Y:\Nmsdk-AxoneTimeLearner-Data').resolve(strict=True);metadata.verify_shared_volume(data)
    need(shutil.disk_usage(data).free>=control.LIMITS['minimum_free_bytes']+control.LIMITS['reserved_bytes'],
        'node_control_disk_preflight')
    def reference_record(record,name):
        path=data/record['archive_relative']
        need(path.stat().st_size==record['bytes'] and sha(path)==record['sha256'],'node_control_changed_reference:'+name)
        return path
    def reference(name):return reference_record(contract[name],name)
    primary=reference('primary_claim');ticket_path=reference('capacity_ticket');pointer_path=reference('metadata_pointer')
    claim=read(primary);ticket=read(ticket_path);pointer=read(pointer_path)
    recovery=contract.get('precalculation_recovery')
    original_attempt=recovery['original_attempt_id']if recovery else contract['attempt_id']
    primary_producer=recovery['original_primary_producer_root_commit']if recovery else contract['producer_root_commit']
    need(claim['kind']=='axone_windows_node_control_primary_claim' and claim['execution_node']==node and
        claim['attempt_id']==original_attempt and claim['case_id']==contract['case_id'] and
        claim['execution_profile']==control.PROFILE and claim['compiled_root_commit']==control.ROOT and
        claim['producer_root_commit']==primary_producer,'node_control_primary_claim_identity')
    if recovery:
        negative=reference_record(recovery['negative_pointer'],'recovery_negative_pointer')
        admission=read(reference_record(recovery['admission'],'recovery_admission'))
        need(admission['kind']=='axone_node_control_precalculation_recovery_admission' and
            admission['execution_node']==node and admission['attempt_id']==contract['attempt_id'] and
            admission['producer_root_commit']==contract['producer_root_commit'] and admission['model_calculate_called'] is False and
            admission['primary_claim']==contract['primary_claim'] and admission['negative_pointer']==recovery['negative_pointer'] and
            read(negative)['status']['native_checks_passed'] is False,'node_control_central_precalculation_recovery')
    need(ticket['kind']=='axone_main_disk_reservation' and ticket['attempt_id']==contract['attempt_id'] and
        ticket['case_id']==contract['case_id'] and ticket['root_commit']==contract['producer_root_commit'] and
        ticket['reserved_bytes']==control.LIMITS['reserved_bytes'] and ticket['purpose']=='native' and
        ticket['storage_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154' and ticket['volume_serial']=='CC129017',
        'node_control_central_capacity_reservation')
    need(pointer['status']['execution_node']==node and pointer['status']['native_checks_passed'] is True and
        pointer['status']['execution_scope']=='cpp_metadata_only' and pointer['status']['process_closure']=='bound_windows_job_closed',
        'node_control_actual_metadata_admission')
    manifest_path=data/pointer['manifest_relative'];need(sha(manifest_path)==pointer['manifest']['sha256'],
        'node_control_metadata_manifest_changed')
    metadata_contract=Path(r'Y:\Nmsdk-AxoneTimeLearner-Exchange\Control\cpp-metadata-185-03\contract.json').resolve(strict=True)
    need(sha(metadata_contract)==contract['metadata_contract_sha256'],'node_control_metadata_contract_changed')
    inherited=read(metadata_contract);source=Path(r'C:\Projects\nmsdk-axone-sdks\2afbe214').resolve(strict=True)
    sys.path[:0]=[str(source),str(source/'Scripts/StructTrain/AxoneTimeLearner')]
    os.environ.update(GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',
        GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false',GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never',GIT_NO_LAZY_FETCH='1')
    os.environ['PATH']=r'C:\Program Files\Git\cmd'+os.pathsep+os.environ.get('PATH','')
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
    from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
    from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory
    closure=source_closure(source);need(closure==inherited['compiled_source_closure'],'node_control_frozen_source')
    source_git=file_record(Path(r'C:\Program Files\Git\cmd\git.exe'))
    backend=file_record(source/'Scripts/StructTrain/TimeLearner/windows_process.py')
    need(inherited['build_flags']['windows_backend_sha256']==backend['sha256'],'node_control_backend_hash')
    protocol=read(source/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P6-main-axone-evaluation-admission-v4.json')
    need(sha(source/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P6-main-axone-evaluation-admission-v4.json')==
        inherited['protocol_sha256'],'node_control_frozen_protocol')
    for record in protocol['source_records']:
        raw=(source/record['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
        need(len(raw)==record['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest()==record['canonical_lf_sha256'],
            'node_control_frozen_source_record:'+record['workspace_path'])
    condition=source/contract['condition_record']['workspace_path'];raw=condition.read_bytes().replace(b'\r\n',b'\n')
    need(len(raw)==contract['condition_record']['canonical_lf_bytes'] and
        hashlib.sha256(raw).hexdigest()==contract['condition_record']['canonical_lf_sha256'],'node_control_fixed_condition')
    transport_path=Path(r'Y:\Nmsdk-AxoneTimeLearner-Exchange\Runtime\2afbe214-01\transport.json').resolve(strict=True)
    need(sha(transport_path)==inherited['runtime_transport_sha256'],'node_control_runtime_transport')
    before=read(transport_path)['files'];base=Path(r'C:\Projects\nmsdk-axone-runtimes\2afbe214-01')
    need(inventory(base)==before,'node_control_private_runtime')
    need(shutil.disk_usage(base).free>=32*control.GIB+sum(v['bytes']for v in before.values()),'node_control_local_runtime_disk')
    runtime=base.parent/contract['attempt_id'];output=data/'NativeChecks'/contract['attempt_id']
    need(not runtime.exists() and not output.exists(),'node_control_no_retry')
    # A permanent receipt prevents two consumers of the same central assignment.
    write(primary.with_suffix('.'+contract['attempt_id'][-2:]+'.started.json'),dict(kind='axone_node_control_start_receipt',execution_node=node,
        attempt_id=contract['attempt_id'],contract_sha256=sha(contract_path),pid=os.getpid()))
    shutil.copytree(base,runtime);need(inventory(runtime)==before,'node_control_runtime_copy_changed');output.mkdir()
    result=dict(kind='axone_windows_node_control_native_gate',schema_version=1,execution_scope=control.PROFILE,
        execution_node=node,complete=False,native_checks_passed=False,expected_cases=1,selected_test_id=control.TEST,
        models_requested=True,models_executed=None,scientific_matrix_executed=False,scientific_verdict=None,compiled_root_commit=control.ROOT)
    try:
        reference_compiler=Path(r'C:\Projects\nmsdk-axone-tools\compiler-reference-2afbe214\cl.exe')
        compiler_transport=Path(r'Y:\Nmsdk-AxoneTimeLearner-Exchange\Tools\compiler-2afbe214-01\transport.json').resolve(strict=True)
        need(sha(compiler_transport)==inherited['compiler_transport_sha256'],'node_control_compiler_transport')
        origin=read(compiler_transport)['compiler_origin'];need(sha(reference_compiler)==origin['sha256'],'node_control_compiler_reference')
        manifest=dict(schema_version=2,windows_source_root=str(source),source_closure=closure,executable=file_record(runtime/'Test_PulseLib_StorageComponents.exe'),
            app_ini=file_record(runtime/'NeuroModelerConsole.ini'),compiler=file_record(reference_compiler),compiler_origin=origin,
            compiler_executed_on_this_node=False,compiled_on='AQUA3060',execution_node=node,build_flags=inherited['build_flags'],
            resolved_libraries=[file_record(runtime/name)for name in before if name.lower().endswith('.dll')],loaded_process_files=None,
            windows_backend=backend,source_git=source_git,loader_environment=dict(PATH=os.pathsep.join((str(runtime),
                str(Path(source_git['path']).parent),r'C:\Windows\System32')),QT_PLUGIN_PATH=None,QT_QPA_PLATFORM='offscreen'))
        manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
        write(output/'runtime.json',manifest);shutil.copy2(contract_path,output/'contract.json');write(output/'runtime-files-before.json',before)
        write(output/'archive-drive-before.json',a.drive_mapping)
        write(output/'source-protocol.json',dict(kind='axone_local_m4_observer_control_contract',schema_version=1,
            protocol_id='P5-local-m4-observer-control-v3',expected_test_ids=[control.TEST],source_records=protocol['source_records'],
            execution_profile=control.PROFILE,producer_root_commit=contract['producer_root_commit'],compiled_root_commit=control.ROOT))
        specification=dict(kind='timelearner_native_test_gate',schema_version=7,runtime_manifest=str(output/'runtime.json'),source_root=str(source),
            expected_test_ids=[control.TEST],maximum_wall_seconds=control.LIMITS['maximum_wall_seconds'],asan_options='',
            cooperative_runtime_capture=True,process_limits={k:control.LIMITS[k]for k in ('memory_bytes','maximum_processes')},
            worker_lock=r'C:\Projects\nmsdk-axone-control\node-serial-control.lock',artifact_directories={})
        write(output/'gate-specification.json',specification);cancel=output/'resource-cancel.json'
        def monitor(state):
            primary_bytes,log_bytes=control.output_bytes(output)
            reason=control.guard_reason(primary_bytes,log_bytes,shutil.disk_usage(data).free)
            if reason and not cancel.exists():write(cancel,dict(reason=reason,observation=state))
        gate=run_native_gate(output/'gate-specification.json',output/'native-gate',monitor=monitor,cancel_file=cancel)
        need(inventory(runtime)==before==inventory(base) and source_closure(source)==closure,'node_control_inputs_changed')
        need(sha(contract_path)==sha(output/'contract.json') and file_record(Path(source_git['path']))==source_git,'node_control_tools_changed')
        write(output/'runtime-files-after.json',inventory(runtime));result.update(complete=True,gate=gate,
            runtime_fingerprint=manifest['runtime_fingerprint'],native_checks_passed=gate.get('validity')=='valid' and gate.get('assertion_status')=='passed')
        process=read(output/'native-gate/process/result.json')
        result['models_executed']=True if result['native_checks_passed'] else (False if process['child_resumed'] is False else None)
    except Exception:result['error']=traceback.format_exc()
    write(output/'result.json',result);print(json.dumps(result));return 0 if result['native_checks_passed'] else 1


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--contract',required=True,type=Path);a=p.parse_args()
    contract=read(a.contract);control.validate(contract,socket.gethostname().upper())
    own=Path(__file__).resolve().parent
    for r in contract['producer_records']:
        raw=(own/Path(r['workspace_path']).name).read_bytes().replace(b'\r\n',b'\n')
        control.need(len(raw)==r['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest()==r['canonical_lf_sha256'],
            'node_control_producer_before_drive_mapping')
    spec=importlib.util.spec_from_file_location('node_control_drive_metadata',own/'Run-AxoneMetadataWorker.py')
    metadata=importlib.util.module_from_spec(spec);spec.loader.exec_module(metadata)
    data=Path(r'Y:\Nmsdk-AxoneTimeLearner-Data').resolve(strict=True);metadata.verify_shared_volume(data)
    from node_archive_drive import archive_drive
    with archive_drive(data,metadata.verify_shared_volume)as mapping:
        a.drive_mapping=mapping;returncode=run(a)
    output=data/'NativeChecks'/contract['attempt_id']
    if output.exists():write(output/'archive-drive-after.json',mapping)
    control.need(mapping['released'] is True,'node_control_temporary_drive_cleanup_failed')
    return returncode


if __name__=='__main__':raise SystemExit(main())
