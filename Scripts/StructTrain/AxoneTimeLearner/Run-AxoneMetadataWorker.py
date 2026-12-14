"""Run exactly the compiled seventeen JSON/provenance checks, never Calculate."""
from __future__ import annotations
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import sys
import traceback

ROOT='2afbe2145151b9f11f9a93649ec1d3a34cb1ae77'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
NODES={'MINIPC':'n08','RYZEN7-5825U':'n14'}


def need(value,reason):
    if not value:raise RuntimeError(reason)


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):return json.loads(Path(path).read_bytes())


def write(path,value):
    with Path(path).open('x',encoding='utf-8',newline='\n')as stream:json.dump(value,stream,indent=2);stream.write('\n')


def verify_shared_volume(data):
    marker=read(data/'archive.root.json')
    need(marker['archive_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154' and marker['computer']=='AQUA3060' and
        marker['volume_serial']=='CC129017' and marker['authoritative_root']==r'E:\Nmsdk-AxoneTimeLearner-Data',
        'metadata_worker_archive_authority')
    need(str(data).lower()==r'\\10.245.1.15\e\nmsdk-axonetimelearner-data'.lower(),'metadata_worker_shared_alias')
    serial=ctypes.c_uint32();filesystem=ctypes.create_unicode_buffer(32)
    query=ctypes.WinDLL('kernel32',use_last_error=True).GetVolumeInformationW
    query.argtypes=[ctypes.c_wchar_p,ctypes.c_wchar_p,ctypes.c_uint32,ctypes.POINTER(ctypes.c_uint32),
        ctypes.POINTER(ctypes.c_uint32),ctypes.POINTER(ctypes.c_uint32),ctypes.c_wchar_p,ctypes.c_uint32]
    query.restype=ctypes.c_int
    need(query(data.anchor,None,0,ctypes.byref(serial),None,None,filesystem,32) and
        format(serial.value,'08X')=='CC129017' and filesystem.value=='NTFS','metadata_worker_actual_shared_volume')
    return marker


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--contract',type=Path,required=True)
    p.add_argument('--attempt-number',type=int,default=1);a=p.parse_args()
    need(type(a.attempt_number) is int and 1<=a.attempt_number<=99,'metadata_worker_attempt_number')
    sys.dont_write_bytecode=True;node=socket.gethostname().upper()
    need(os.name=='nt' and node in NODES,'metadata_worker_declared_windows_node')
    need(sys.version_info[:3]==(3,13,17) and
        Path(sys.base_prefix).resolve()==Path(r'C:\Projects\nmsdk-axone-tools\python313-3.13.17').resolve(),
        'metadata_worker_private_python_required')
    data=Path(r'Y:\Nmsdk-AxoneTimeLearner-Data').resolve(strict=True);marker=verify_shared_volume(data)
    contract_path=a.contract.resolve(strict=True);contract_hash=sha(contract_path);contract=read(contract_path)
    need(contract['kind']=='axone_cpp_metadata_execution_contract' and contract['schema_version']==1 and
        contract['compiled_root_commit']==ROOT and contract['execution_scope']=='cpp_metadata_only' and
        contract['models_executed_by_tests'] is False,'metadata_worker_contract_scope')
    producer=Path(__file__).resolve(strict=True);raw=producer.read_bytes().replace(b'\r\n',b'\n')
    need(len(raw)==contract['producer']['canonical_lf_bytes'] and
        hashlib.sha256(raw).hexdigest()==contract['producer']['canonical_lf_sha256'],'metadata_worker_producer_changed')
    source=Path(r'C:\Projects\nmsdk-axone-sdks\2afbe214').resolve(strict=True)
    sys.path[:0]=[str(source),str(source/SCRIPTS)]
    os.environ.update(GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',
        GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false',GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never',GIT_NO_LAZY_FETCH='1')
    os.environ['PATH']=r'C:\Program Files\Git\cmd'+os.pathsep+os.environ.get('PATH','')
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
    from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
    from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory
    import generate_main_axone_evaluation_source as generator
    closure=source_closure(source);need(closure==contract['compiled_source_closure'],'metadata_worker_exact_source_closure')
    source_git=file_record(Path(r'C:\Program Files\Git\cmd\git.exe'))
    backend=file_record(source/'Scripts/StructTrain/TimeLearner/windows_process.py')
    need(contract['build_flags'].get('windows_backend_sha256')==backend['sha256'],'metadata_worker_preregistered_backend_hash')
    protocol_path=source/(BASE+'protocols/P6-main-axone-evaluation-admission-v4.json')
    protocol=read(protocol_path);expected=['P6MainPlan.'+name for name in generator.PLAN_TESTS]
    need(protocol['kind']=='axone_main_evaluation_admission_v4_contract' and
        protocol['protocol_id']=='P6-main-axone-evaluation-admission-v9' and len(expected)==17 and
        expected==protocol['expected_test_ids']==contract['expected_test_ids'] and
        protocol['model_calculate_called_by_tests'] is False and sha(protocol_path)==contract['protocol_sha256'],
        'metadata_worker_exact_seventeen_no_calculate')
    for r in protocol['source_records']:
        raw=(source/r['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
        need(len(raw)==r['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest()==r['canonical_lf_sha256'],
            'metadata_worker_declared_source_changed:'+r['workspace_path'])
    transport_path=Path(r'Y:\Nmsdk-AxoneTimeLearner-Exchange\Runtime\2afbe214-01\transport.json').resolve(strict=True)
    need(sha(transport_path)==contract['runtime_transport_sha256'],'metadata_worker_runtime_transport_changed')
    transport=read(transport_path);base=Path(r'C:\Projects\nmsdk-axone-runtimes\2afbe214-01').resolve(strict=True)
    need(inventory(base)==transport['files'],'metadata_worker_private_runtime_changed')
    compiler_transport_path=Path(r'Y:\Nmsdk-AxoneTimeLearner-Exchange\Tools\compiler-2afbe214-01\transport.json').resolve(strict=True)
    need(sha(compiler_transport_path)==contract['compiler_transport_sha256'],'metadata_worker_compiler_transport_changed')
    compiler_transport=read(compiler_transport_path)
    reference=Path(r'C:\Projects\nmsdk-axone-tools\compiler-reference-2afbe214\cl.exe')
    if not reference.exists():
        reference.parent.mkdir(parents=True,exist_ok=False);shutil.copy2(compiler_transport_path.parent/'cl.exe',reference)
    need(sha(reference)==compiler_transport['compiler_origin']['sha256'] and
        reference.stat().st_size==compiler_transport['compiler_origin']['size'],'metadata_worker_compiler_reference_changed')
    number=f'{a.attempt_number:02d}'
    label='main-evaluation-admission-full-2afbe214-'+NODES[node]+'-'+number
    output=data/'NativeChecks'/label;runtime=base.parent/('metadata-'+NODES[node]+'-2afbe214-'+number)
    need(not output.exists() and not runtime.exists(),'metadata_worker_fresh_output_and_runtime')
    shutil.copytree(base,runtime);before=inventory(runtime);need(before==transport['files'],'metadata_worker_runtime_copy_changed')
    output.mkdir()
    result=dict(kind='axone_cpp_metadata_native_gate',schema_version=1,execution_scope='cpp_metadata_only',execution_node=node,
        complete=False,native_checks_passed=False,expected_cases=17,selected_test_id=None,models_executed=False,
        scientific_verdict=None,compiled_root_commit=ROOT,metadata_attempt_number=a.attempt_number)
    try:
        manifest=dict(schema_version=2,windows_source_root=str(source),source_closure=closure,
            executable=file_record(runtime/'Test_PulseLib_StorageComponents.exe'),app_ini=file_record(runtime/'NeuroModelerConsole.ini'),
            compiler=file_record(reference),compiler_origin=compiler_transport['compiler_origin'],compiler_executed_on_this_node=False,
            compiled_on='AQUA3060',execution_node=node,build_flags=contract['build_flags'],
            resolved_libraries=[file_record(runtime/name)for name in before if name.lower().endswith('.dll')],
            loaded_process_files=None,windows_backend=backend,source_git=source_git,
            loader_environment=dict(PATH=os.pathsep.join((str(runtime),str(Path(source_git['path']).parent),
                r'C:\Windows\System32')),QT_PLUGIN_PATH=None,QT_QPA_PLATFORM='offscreen'))
        manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
        write(output/'runtime.json',manifest);write(output/'source-protocol.json',protocol);shutil.copy2(contract_path,output/'contract.json')
        write(output/'runtime-files-before.json',before)
        write(output/'producer.json',dict(path=str(producer),sha256=sha(producer),python=file_record(Path(sys.executable)),**contract['producer']))
        write(output/'archive-alias.json',dict(execution_node=node,archive_authority='AQUA3060',archive_id=marker['archive_id'],
            authoritative_root=marker['authoritative_root'],requested_root=r'Y:\Nmsdk-AxoneTimeLearner-Data',resolved_root=str(data)))
        lock=Path(r'C:\Projects\nmsdk-axone-control\cpp-metadata-worker.lock');lock.parent.mkdir(parents=True,exist_ok=True)
        specification=dict(kind='timelearner_native_test_gate',schema_version=7,runtime_manifest=str(output/'runtime.json'),
            source_root=str(source),expected_test_ids=expected,maximum_wall_seconds=600,asan_options='',
            cooperative_runtime_capture=True,process_limits=dict(memory_bytes=2*1024**3,maximum_processes=8),
            worker_lock=str(lock),artifact_directories={})
        write(output/'gate-specification.json',specification);gate=run_native_gate(output/'gate-specification.json',output/'native-gate')
        need(inventory(runtime)==before==inventory(base) and source_closure(source)==closure,'metadata_worker_inputs_changed')
        need(file_record(Path(source_git['path']))==source_git,'metadata_worker_source_git_changed')
        need(sha(contract_path)==contract_hash==sha(output/'contract.json'),'metadata_worker_contract_changed')
        write(output/'runtime-files-after.json',inventory(runtime))
        result.update(complete=True,gate=gate,runtime_fingerprint=manifest['runtime_fingerprint'],
            native_checks_passed=gate.get('validity')=='valid' and gate.get('assertion_status')=='passed')
    except Exception:result['error']=traceback.format_exc()
    write(output/'result.json',result);print(json.dumps(result))
    return 0 if result['native_checks_passed'] else 1


if __name__=='__main__':raise SystemExit(main())
