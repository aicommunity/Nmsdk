"""Run the exact admitted 25 provenance checks on a private 0af worker copy.

No Calculate, scientific matrix, Train, Cal or Test is authorized here.
"""
import argparse,hashlib,importlib.util,json,os,shutil,socket,sys,traceback
from pathlib import Path
ROOT='0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e'
PROTOCOL='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P6-main-bound-admission-v1.json'
PROTOCOL_SHA='c459ee61b7c4dda0113bc98143f5ce4d7bd3020be6526ea73db0ec2988c819bd'
NODES={'MINIPC':'n08','RYZEN7-5825U':'n14'}
def need(value,reason):
    if not value:raise RuntimeError('bound_metadata_'+reason)
def read(path):return json.loads(Path(path).read_bytes())
def sha(path):
    with Path(path).open('rb')as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def write(path,value):
    with path.open('x',encoding='utf-8',newline='\n')as stream:
        json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--contract',required=True,type=Path);a=parser.parse_args()
    sys.dont_write_bytecode=True;node=socket.gethostname().upper()
    need(os.name=='nt' and node in NODES,'declared_node')
    need(sys.version_info[:3]==(3,13,17) and Path(sys.base_prefix).resolve()==
         Path(r'C:\Projects\nmsdk-axone-tools\python313-3.13.17').resolve(),'private_python')
    contract_path=a.contract.resolve(strict=True);contract=read(contract_path);contract_sha=sha(contract_path)
    need(contract['kind']=='axone_bound_worker_cpp25_contract' and contract['compiled_root_commit']==ROOT,'contract_identity')
    producer=Path(__file__).resolve();need(sha(producer)==contract['producer']['sha256'] and
        producer.stat().st_size==contract['producer']['bytes'],'published_producer')
    data=Path(r'Y:\Nmsdk-AxoneTimeLearner-Data').resolve(strict=True)
    source=Path(r'C:\Projects\nmsdk-axone-sdks\0af2f8e0').resolve(strict=True)
    sys.path[:0]=[str(source),str(source/'Scripts/StructTrain/AxoneTimeLearner')]
    spec=importlib.util.spec_from_file_location('bound_archive_guard',source/'Scripts/StructTrain/AxoneTimeLearner/Run-AxoneMetadataWorker.py')
    guard=importlib.util.module_from_spec(spec);spec.loader.exec_module(guard);guard.verify_shared_volume(data)
    os.environ.update(GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',
        GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false',GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never',GIT_NO_LAZY_FETCH='1')
    os.environ['PATH']=r'C:\Program Files\Git\cmd'+os.pathsep+os.environ.get('PATH','')
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
    from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
    from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory
    transport_path=Path(r'Y:\Nmsdk-AxoneTimeLearner-Exchange\Runtime\0af2f8e0-01\transport.json').resolve(strict=True)
    need(sha(transport_path)==contract['runtime_transport_sha256'],'transport_hash');transport=read(transport_path)
    need(transport['compiled_root_commit']==ROOT and transport['preparation_complete'] and
        transport['admission_manifest_sha256']=='f515837c863f4354d0235a800eec6b5571f7bf4c5c5f564658bdac103e5656fc','admitted_transport')
    closure=source_closure(source);need(closure==transport['compiled_source_closure'],'actual_source_closure')
    protocol_path=source/PROTOCOL;need(sha(protocol_path)==PROTOCOL_SHA,'protocol_hash');protocol=read(protocol_path)
    expected=protocol['expected_test_ids'];need(protocol['kind']=='axone_main_evaluation_admission_v5_contract' and
        protocol['protocol_id']=='P6-main-axone-evaluation-admission-v10' and len(expected)==len(set(expected))==25 and
        protocol['model_calculate_called_by_tests'] is False,'exact_cpp25_no_calculate')
    for row in protocol['source_records']:
        raw=(source/row['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
        need(len(raw)==row['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest()==row['canonical_lf_sha256'],
            'declared_source:'+row['workspace_path'])
    base=Path(r'C:\Projects\nmsdk-axone-runtimes\0af2f8e0-01');before=inventory(base)
    need(before==transport['files'],'runtime_inventory')
    compiler_transport_path=Path(r'Y:\Nmsdk-AxoneTimeLearner-Exchange\Tools\compiler-0af2f8e0-01\transport.json').resolve(strict=True)
    need(sha(compiler_transport_path)==transport['compiler_transport_sha256'],'compiler_transport')
    origin=read(compiler_transport_path)['compiler_origin'];compiler=Path(r'C:\Projects\nmsdk-axone-tools\compiler-reference-0af2f8e0\cl.exe')
    if not compiler.exists():
        compiler.parent.mkdir(parents=True,exist_ok=False);shutil.copy2(compiler_transport_path.parent/'cl.exe',compiler)
    need(sha(compiler)==origin['sha256'] and compiler.stat().st_size==origin['size'],'compiler_reference')
    need(shutil.disk_usage(base).free>=32*1024**3 and shutil.disk_usage(data).free>=64*1024**3,'free_space')
    label='main-evaluation-admission-full-0af2f8e0-'+NODES[node]+'-01'
    output=data/'NativeChecks'/label;runtime=base.parent/('metadata-'+NODES[node]+'-0af2f8e0-01')
    need(not output.exists() and not runtime.exists(),'no_retry')
    output.mkdir();shutil.copytree(base,runtime);need(inventory(runtime)==before,'runtime_copy')
    result=dict(kind='axone_bound_worker_cpp25_result',compiled_root_commit=ROOT,execution_node=node,
        complete=False,native_checks_passed=False,models_executed=False,compiler_executed=False,expected_cases=25,
        scientific_execution_authorized=False,producer_root_commit=contract['producer_root_commit'])
    try:
        git=file_record(Path(r'C:\Program Files\Git\cmd\git.exe'))
        backend=file_record(source/'Scripts/StructTrain/TimeLearner/windows_process.py')
        need(backend['sha256']==transport['build_flags']['windows_backend_sha256'],'backend_hash')
        manifest=dict(schema_version=2,windows_source_root=str(source),source_closure=closure,
            executable=file_record(runtime/'Test_PulseLib_StorageComponents.exe'),app_ini=file_record(runtime/'NeuroModelerConsole.ini'),
            compiler=file_record(compiler),compiler_origin=origin,compiler_executed_on_this_node=False,compiled_on='AQUA3060',
            execution_node=node,build_flags=transport['build_flags'],resolved_libraries=[file_record(runtime/name)for name in before if name.lower().endswith('.dll')],
            loaded_process_files=None,windows_backend=backend,source_git=git,loader_environment=dict(
                PATH=os.pathsep.join((str(runtime),str(Path(git['path']).parent),r'C:\Windows\System32')),QT_PLUGIN_PATH=None,QT_QPA_PLATFORM='offscreen'))
        manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
        write(output/'runtime.json',manifest);write(output/'source-protocol.json',protocol)
        shutil.copy2(contract_path,output/'contract.json');write(output/'runtime-files-before.json',before)
        specification=dict(kind='timelearner_native_test_gate',schema_version=7,runtime_manifest=str(output/'runtime.json'),
            source_root=str(source),expected_test_ids=expected,maximum_wall_seconds=600,asan_options='',
            cooperative_runtime_capture=True,process_limits=dict(memory_bytes=2*1024**3,maximum_processes=8),
            worker_lock=r'C:\Projects\nmsdk-axone-control\cpp-metadata-worker.lock',artifact_directories={})
        write(output/'gate-specification.json',specification)
        gate=run_native_gate(output/'gate-specification.json',output/'native-gate')
        need(inventory(runtime)==before==inventory(base) and source_closure(source)==closure,'inputs_unchanged')
        need(sha(contract_path)==contract_sha==sha(output/'contract.json') and sha(producer)==contract['producer']['sha256'],'producer_unchanged')
        write(output/'runtime-files-after.json',inventory(runtime))
        result.update(complete=True,gate=gate,runtime_fingerprint=manifest['runtime_fingerprint'],
            native_checks_passed=gate.get('validity')=='valid' and gate.get('assertion_status')=='passed')
    except Exception:result['error']=traceback.format_exc()
    write(output/'result.json',result)
    print(json.dumps(result));return 0 if result['native_checks_passed']else 1
if __name__=='__main__':raise SystemExit(main())
