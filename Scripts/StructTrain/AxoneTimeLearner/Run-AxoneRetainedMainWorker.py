"""Execute one newly admitted missing P6 tail, with no Train or Cal."""
import argparse,hashlib,importlib.util,json,os,shutil,socket,sys,traceback
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import qualified_axone_runtime as qualified
import retained_main_runtime_contract as contract_rules
import retained_main_group_admission as group_admission
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
def read(p):return json.loads(Path(p).read_bytes())
def write(p,v):
    with Path(p).open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
def load(name,p):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--contract',type=Path,required=True)
    p.add_argument('--runtime-manifest',type=Path,required=True)
    p.add_argument('--native-group-ticket',type=Path,required=True);a=p.parse_args()
    need=qualified.need;node=socket.gethostname().upper();need(os.name=='nt'and node=='AQUA3060','authority_only')
    os.environ.update(GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false',
        GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never',GIT_NO_LAZY_FETCH='1');os.environ['PATH']=str(Path(GIT).parent)+os.pathsep+os.environ.get('PATH','')
    path=a.contract.resolve(strict=True);before_contract=qualified.record(path);value=read(path)
    need(value['runtime_profile']=='retained_main','fixed_kernel_profile')
    sdk=Path(r'C:\Projects\nmsdk-axone-sdks\63e99adf');sys.path[:0]=[str(sdk),str(sdk/'Scripts/StructTrain/AxoneTimeLearner')]
    from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,supported_specification
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory
    from Scripts.StructTrain.AxoneTimeLearner.main_execution_budget import OutputBudgetGuard,validate_limits
    seal=load('retained_worker_archive_guard',sdk/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py')
    checked,marker,_=seal.root_identity(DATA,'7d37d9df-beda-4bdd-9cc2-7068e364f154');need(checked==DATA,'actual_archive')
    context=qualified.load('retained_main',node,DATA,value['metadata_pointer'])
    index=read(sdk/(BASE+'P6/retained-main-continuation-v1/index.json'));records=index['configurations'];ids=[Path(r['workspace_path']).stem for r in records]
    need(value['case_id']in ids and len(ids)==10,'one_declared_tail');ordinal=ids.index(value['case_id']);r=records[ordinal]
    raw=qualified.member(sdk,r['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
    need(len(raw)==r['canonical_lf_bytes']and hashlib.sha256(raw).hexdigest()==r['canonical_lf_sha256'],'condition_hash');condition=json.loads(raw)
    original=read(sdk/condition['original_configuration_record']['workspace_path'])
    contract_rules.validate(value,condition,original,r,ordinal,node);limits=value['execution_limits'];validate_limits(limits)
    need(value['runtime_fingerprint']==context['runtime']['runtime_fingerprint'],'captured_kernel_fingerprint')
    own=Path(__file__).resolve().parent
    for r in value['producer_records']:
        raw=(own/Path(r['workspace_path']).name).read_bytes().replace(b'\r\n',b'\n')
        need(len(raw)==r['canonical_lf_bytes']and hashlib.sha256(raw).hexdigest()==r['canonical_lf_sha256'],'published_producer')
    qualified.numerical_admission(context,DATA,value['numerical_admission_pointer'],load('retained_worker_current_seal',own/'Seal-Server15Attempt.py'))
    primary=qualified.reference(DATA,value['primary_claim']);claim=read(primary);ticket=read(qualified.reference(DATA,value['capacity_ticket']))
    need(claim['kind']=='axone_retained_main_dispatch_claim'and claim['primary_identity']==value['primary_identity']and
        claim['attempt_id']==value['attempt_id']and claim['execution_node']==node,'primary_claim')
    need(ticket['kind']=='axone_main_disk_reservation'and ticket['attempt_id']==value['attempt_id']and ticket['case_id']==value['case_id']and
        ticket['root_commit']==value['producer_root_commit']and ticket['purpose']=='native'and ticket['storage_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154'and
        ticket['volume_serial']==marker['volume_serial']and ticket['reserved_bytes']>=limits['maximum_primary_bytes']+1024**3,'capacity_ticket')
    output=DATA/'NativeChecks'/value['attempt_id'];runtime=context['base'].parent/value['attempt_id']
    need(not output.exists()and inventory(runtime)==context['files'],'no_native_retry_and_prepared_exact_runtime')
    external=[]
    for name,r in value['external_data_inputs'].items():
        p=qualified.reference(DATA,r);external.append(dict(name=name,path=str(p),**qualified.record(p)))
    required={condition[k]['data_relative_path']for k in('post_cal_archive','pre_test_lock','original_test0_trace','partial_analysis_result')}
    required|={condition[k]['archive_relative']for k in('original_native_pointer','partial_analysis_pointer')}
    need(required<={r['archive_relative']for r in value['external_data_inputs'].values()},'all_native_inputs_declared')
    need(shutil.disk_usage(DATA).free>=limits['minimum_free_bytes']+limits['maximum_primary_bytes']and shutil.disk_usage(runtime.parent).free>=32*1024**3,'disk_preflight')
    def admission():return group_admission.admit(a.native_group_ticket.resolve(strict=True),source_root=sdk,source_root_commit=context['root'],
        data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',runtime=runtime,protocol=sdk/group_admission.INDEX,
        selected_test_id=value['expected_test_ids'][0],output=output,memory_bytes=limits['maximum_memory_bytes'],wall_seconds=limits['maximum_wall_seconds'])
    admitted=admission();need(admitted['case_id']==value['case_id'],'exact_live_retained_worker_slot')
    runtime_manifest=a.runtime_manifest.resolve(strict=True)
    need(runtime_manifest==DATA/'Experiments/retained-main-tails-63e99adf-01'/('runtime-'+str(ordinal).zfill(3)+'.json'),'prepared_runtime_manifest_scope')
    # Schema8 permits eight inputs. Its seventh is the archive marker; bind
    # the six coordinator records in one additional immutable JSON ledger.
    bindings=[*admitted['external_data_inputs'],dict(name='retained_private_runtime_manifest',path=str(runtime_manifest),**qualified.record(runtime_manifest))]
    for r in bindings:need(qualified.record(r['path'])=={k:r[k]for k in('bytes','sha256')},'live_group_input_bytes')
    bundle=runtime_manifest.with_name('admission-'+str(ordinal).zfill(3)+'.json')
    write(bundle,dict(kind='axone_retained_live_group_input_ledger',records=bindings))
    external.append(dict(name='retained_live_group_inputs',path=str(bundle),**qualified.record(bundle)))
    specification=dict(kind='timelearner_native_test_gate',schema_version=8,runtime_manifest=str(output/'runtime.json'),source_root=str(sdk),
        expected_test_ids=value['expected_test_ids'],maximum_wall_seconds=limits['maximum_wall_seconds'],asan_options='',cooperative_runtime_capture=True,
        process_limits=dict(memory_bytes=limits['maximum_memory_bytes'],maximum_processes=8),
        worker_lock=admitted['slot_lock'],artifact_directories={},data_inputs=external)
    need(supported_specification(specification),'supported_exact_native_backend_specification')
    write(primary.with_suffix('.started.json'),dict(kind='axone_retained_main_native_start',attempt_id=value['attempt_id'],contract_sha256=before_contract['sha256'],pid=os.getpid()))
    output.mkdir()
    result=dict(kind='axone_retained_main_native_result',schema_version=1,compiled_root_commit=context['root'],producer_root_commit=value['producer_root_commit'],
        case_id=value['case_id'],execution_node=node,complete=False,native_checks_passed=False,expected_cases=1,selected_test_id=value['expected_test_ids'][0],
        models_requested=True,models_executed=False,native_controller_called=False,training_executed=False,calibration_executed=False,original_native_execution_verified=False,original_runtime_uncertainty_preserved=True)
    try:
        # The coordinator made and verified this private runtime before binding
        # its exact inventory into the ticket. The worker must not replace it.
        need(inventory(runtime)==context['files'],'admitted_private_runtime')
        manifest=read(runtime_manifest);need(manifest['runtime_fingerprint']==value['runtime_fingerprint']and manifest['source_closure']==context['runtime']['source_closure']and
            Path(manifest['executable']['path']).parent==runtime,'admitted_private_runtime_manifest')
        write(output/'runtime.json',manifest);write(output/'runtime-files-before.json',context['files']);shutil.copy2(path,output/'contract.json')
        write(output/'native-group-admission-before.json',admitted)
        recipe=dict(kind='axone_retained_main_continuation_execution',schema_version=1,protocol_id=contract_rules.PROFILE,
            compiled_root_commit=context['root'],expected_test_ids=value['expected_test_ids'],source_records=context['recipe']['source_records'])
        write(output/'source-protocol.json',recipe);write(output/'gate-specification.json',specification)
        guard=OutputBudgetGuard(output,output/'resource-cancel.json',limits);write(output/'resource-preflight.json',guard.preflight())
        result.update(native_controller_called=True,models_executed=None)
        gate=run_native_gate(output/'gate-specification.json',output/'native-gate',monitor=guard,cancel_file=output/'resource-cancel.json')
        need(admission()==admitted,'live_retained_worker_binding_changed');write(output/'native-group-admission-after.json',admitted)
        for r in bindings:need(qualified.record(r['path'])=={k:r[k]for k in('bytes','sha256')},'live_group_inputs_changed')
        need(inventory(runtime)==inventory(context['base'])==context['files']and source_closure(sdk)==manifest['source_closure'],'unchanged_inputs')
        need(qualified.record(path)==before_contract and qualified.record(output/'contract.json')==before_contract,'unchanged_contract')
        for r in value['external_data_inputs'].values():qualified.reference(DATA,r)
        write(output/'runtime-files-after.json',context['files']);process=read(output/'native-gate/process/result.json')
        result.update(complete=True,gate=gate,runtime_fingerprint=manifest['runtime_fingerprint'],native_checks_passed=gate.get('validity')=='valid'and gate.get('assertion_status')=='passed',
            models_executed=True if gate.get('assertion_status')=='passed'else(False if not process['child_resumed']else None))
    except Exception:result['error']=traceback.format_exc()
    write(output/'result.json',result)
    return 0 if result['native_checks_passed']else 1
if __name__=='__main__':raise SystemExit(main())
