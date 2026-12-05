"""One fixed, nonplastic nine-window physical control of the new b80 runtime."""
import argparse,contextlib,copy,hashlib,importlib.util,json,os,shutil,socket,sys,traceback
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import host_runtime_control as control
def read(path):return json.loads(Path(path).read_bytes())
def sha(path):
    with Path(path).open('rb')as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def write(path,value):
    with Path(path).open('x',encoding='utf-8',newline='\n')as stream:
        json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n');stream.flush();os.fsync(stream.fileno())
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--contract',required=True,type=Path);a=p.parse_args()
    node=socket.gethostname().upper();need=control.need;need(os.name=='nt','windows')
    contract_path=a.contract.resolve(strict=True);contract=read(contract_path)
    # Shape/path scope first; the real independent fingerprint comparison is
    # repeated below after loading and hashing the sealed CPP33 admission.
    control.validate(contract,node,contract.get('runtime_fingerprint'))
    own=Path(__file__).resolve().parent
    for row in contract['producer_records']:
        raw=(own/Path(row['workspace_path']).name).read_bytes().replace(b'\r\n',b'\n')
        need(len(raw)==row['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest()==row['canonical_lf_sha256'],'published_producer')
    source=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b').resolve(strict=True)
    sys.path[:0]=[str(source),str(source/'Scripts/StructTrain/AxoneTimeLearner')]
    local=node=='AQUA3060'
    data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data'if local else r'Y:\Nmsdk-AxoneTimeLearner-Data').resolve(strict=True)
    exchange=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange'if local else r'Y:\Nmsdk-AxoneTimeLearner-Exchange').resolve(strict=True)
    guard=load(source/'Scripts/StructTrain/AxoneTimeLearner/Run-AxoneMetadataWorker.py','bound_control_archive_guard')
    if local:
        legacy_seal=load(source/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py','bound_control_local_archive')
        checked,marker,_=legacy_seal.root_identity(data,'7d37d9df-beda-4bdd-9cc2-7068e364f154');need(checked==data,'local_archive')
        git=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
    else:
        need(sys.version_info[:3]==(3,13,17) and Path(sys.base_prefix).resolve()==
            Path(r'C:\Projects\nmsdk-axone-tools\python313-3.13.17').resolve(),'private_python')
        guard.verify_shared_volume(data);git=Path(r'C:\Program Files\Git\cmd\git.exe')
    os.environ.update(GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',
        GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false',GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never',GIT_NO_LAZY_FETCH='1')
    os.environ['PATH']=str(git.parent)+os.pathsep+os.environ.get('PATH','')
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
    from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
    from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory
    def reference(row):
        path=data/row['archive_relative'];need(path.stat().st_size==row['bytes'] and sha(path)==row['sha256'],'immutable_reference');return path
    primary=reference(contract['primary_claim']);claim=read(primary);ticket=read(reference(contract['capacity_ticket']))
    need(claim['kind']=='axone_host_runtime_control_primary_claim' and claim['contract_identity']==contract['primary_identity'] and
        claim['attempt_id']==contract['attempt_id'] and claim['execution_node']==node,'primary_claim')
    need(ticket['kind']=='axone_main_disk_reservation' and ticket['attempt_id']==contract['attempt_id'] and
        ticket['root_commit']==contract['producer_root_commit'] and ticket['case_id']==contract['case_id'] and
        ticket['reserved_bytes']==control.LIMITS['reserved_bytes'] and ticket['purpose']=='native' and
        ticket['storage_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154' and ticket['volume_serial']=='CC129017','capacity_ticket')
    pointer=read(reference(contract['metadata_pointer']));manifest_path=data/pointer['manifest_relative']
    need(sha(manifest_path)==pointer['manifest']['sha256'] and pointer['status']['native_checks_passed'] is True and
        pointer['status']['process_closure']=='bound_windows_job_closed','metadata_admission')
    meta=data/pointer['attempt_relative'];meta_result=read(meta/'result.json');metadata=read(meta/'runtime.json')
    need(meta_result['expected_cases']==33 and meta_result['native_checks_passed'] is True and
        meta_result['runtime_fingerprint']==contract['runtime_fingerprint'],'actual_cpp33')
    control.validate(contract,node,meta_result['runtime_fingerprint'])
    for name,row in read(manifest_path)['files'].items():
        path=meta/name;need(path.stat().st_size==row['bytes'] and sha(path)==row['sha256'],'sealed_metadata_file')
    before_source=source_closure(source);need(before_source==metadata['source_closure'] and before_source['root']['head']==control.ROOT,'compiled_source')
    protocol=read(meta/'source-protocol.json')
    for row in protocol['source_records']:
        raw=(source/row['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
        need(len(raw)==row['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest()==row['canonical_lf_sha256'],'compiled_source_record')
    condition_path=source/control.CONDITION;raw=condition_path.read_bytes().replace(b'\r\n',b'\n');condition=json.loads(raw)
    need(len(raw)==contract['condition_record']['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest()==
        contract['condition_record']['canonical_lf_sha256'],'condition_hash')
    need(condition['role']=='prealigned_frozen_control' and condition['plasticity_enabled']is False and
        len(condition['source_isi_s'])==4,'fixed_nonplastic_M4')
    transport_path=exchange/'Runtime/b80d969b-01/transport.json'
    need(sha(transport_path)==contract['runtime_transport_sha256'],'transport_hash');transport=read(transport_path)
    base=data/'Runtime/engineering-host33-b80d969b-01-projection'if local else Path(r'C:\Projects\nmsdk-axone-runtimes\b80d969b-01')
    before=inventory(base);need(before==transport['files'],'runtime_inventory')
    need(shutil.disk_usage(base).free>=32*control.GIB and shutil.disk_usage(data).free>=
        control.LIMITS['minimum_free_bytes']+control.LIMITS['reserved_bytes'],'free_disk')
    runtime=base.parent/contract['attempt_id'];output=data/'NativeChecks'/contract['attempt_id']
    need(not runtime.exists() and not output.exists(),'no_retry')
    from node_archive_drive import archive_drive
    mapping_context=contextlib.nullcontext(dict(released=True,preexisting_local_authority=True))if local else archive_drive(data,guard.verify_shared_volume)
    with mapping_context as mapping:
        write(primary.with_suffix('.started.json'),dict(kind='axone_bound_runtime_control_start',attempt_id=contract['attempt_id'],
            execution_node=node,contract_sha256=sha(contract_path),pid=os.getpid()))
        output.mkdir();shutil.copytree(base,runtime);need(inventory(runtime)==before,'private_runtime_copy')
        result=dict(kind='axone_host_runtime_physical_control',schema_version=1,compiled_root_commit=control.ROOT,
            execution_node=node,execution_scope=control.PROFILE,producer_root_commit=contract['producer_root_commit'],
            complete=False,native_checks_passed=False,expected_cases=1,selected_test_id=control.TEST,
            models_requested=True,models_executed=None,plasticity_enabled=False,scientific_matrix_executed=False)
        try:
            manifest=copy.deepcopy(metadata)
            for name in('executable','app_ini'):
                previous=manifest[name];current=file_record(runtime/Path(previous['path']).name)
                need(all(current[k]==previous[k]for k in('size','sha256')),'changed_'+name);manifest[name]=current
            manifest['resolved_libraries']=[file_record(runtime/Path(row['path']).name)for row in metadata['resolved_libraries']]
            need([r['sha256']for r in manifest['resolved_libraries']]==[r['sha256']for r in metadata['resolved_libraries']],'changed_libraries')
            manifest.update(loaded_process_files=None,loader_environment=dict(PATH=os.pathsep.join((str(runtime),str(git.parent),r'C:\Windows\System32')),
                QT_PLUGIN_PATH=None,QT_QPA_PLATFORM='offscreen'))
            manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
            need(manifest['runtime_fingerprint']==contract['runtime_fingerprint'],'runtime_fingerprint')
            write(output/'runtime.json',manifest);shutil.copy2(contract_path,output/'contract.json');write(output/'runtime-files-before.json',before)
            write(output/'archive-drive-before.json',mapping)
            write(output/'source-protocol.json',dict(kind='axone_local_m4_observer_control_contract',schema_version=1,
                protocol_id='P5-local-m4-observer-control-v3',expected_test_ids=[control.TEST],source_records=protocol['source_records'],
                execution_profile=control.PROFILE,compiled_root_commit=control.ROOT,producer_root_commit=contract['producer_root_commit']))
            specification=dict(kind='timelearner_native_test_gate',schema_version=7,runtime_manifest=str(output/'runtime.json'),source_root=str(source),
                expected_test_ids=[control.TEST],maximum_wall_seconds=control.LIMITS['maximum_wall_seconds'],asan_options='',
                cooperative_runtime_capture=True,process_limits={k:control.LIMITS[k]for k in('memory_bytes','maximum_processes')},
                worker_lock=r'C:\Projects\nmsdk-axone-control\host-runtime-control-worker.lock',artifact_directories={})
            write(output/'gate-specification.json',specification);cancel=output/'resource-cancel.json'
            def monitor(observation):
                primary_bytes,logs=control.output_bytes(output);reason=control.guard_reason(primary_bytes,logs,shutil.disk_usage(data).free)
                if reason and not cancel.exists():write(cancel,dict(reason=reason,observation=observation))
            gate=run_native_gate(output/'gate-specification.json',output/'native-gate',monitor=monitor,cancel_file=cancel)
            need(inventory(base)==before==inventory(runtime) and source_closure(source)==before_source,'inputs_changed')
            need(sha(contract_path)==sha(output/'contract.json'),'contract_changed');write(output/'runtime-files-after.json',before)
            process=read(output/'native-gate/process/result.json')
            result.update(complete=True,gate=gate,runtime_fingerprint=manifest['runtime_fingerprint'],
                native_checks_passed=gate.get('validity')=='valid' and gate.get('assertion_status')=='passed',
                models_executed=True if gate.get('assertion_status')=='passed'else(False if not process['child_resumed']else None))
        except Exception:result['error']=traceback.format_exc()
        write(output/'result.json',result)
    write(output/'archive-drive-after.json',mapping);need(mapping['released']is True,'temporary_drive_not_released')
    print(json.dumps(result));return 0 if result['native_checks_passed']else 1
if __name__=='__main__':raise SystemExit(main())
