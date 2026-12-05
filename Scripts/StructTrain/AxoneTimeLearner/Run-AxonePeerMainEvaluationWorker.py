"""One first P6 execution on AQ/MINIPC/RYZEN, with unchanged scientific input."""
import argparse,copy,hashlib,importlib.util,json,os,shutil,socket,sys,traceback
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import qualified_axone_runtime as q
import peer_main_evaluation as p
import peer_main_group_admission as group
GIB=1024**3
def read(path):return json.loads(Path(path).read_bytes())
def write(path,value):
    with Path(path).open('x',encoding='utf-8',newline='\n')as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('contract','local-data','runtime-manifest','native-group-ticket'):parser.add_argument('--'+name,type=Path,required=True)
    a=parser.parse_args();node=socket.gethostname().upper();p.need(os.name=='nt'and node in p.NODES,'actual_node')
    contract_path=a.contract.resolve(strict=True);value=read(contract_path);p.need(value['compiled_root_commit']==p.ROOT,'compiled_kernel')
    index=read(contract_path.parent/'index.json');publication=contract_path.parent/'publication.json'
    p.publication_valid(read(publication),index,q.record(contract_path.parent/'index.json'))
    p.need(q.record(contract_path)==read(publication)['configuration_records'][contract_path.name],'published_own_configuration')
    source=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');sys.path.insert(0,str(source));git=Path(r'C:\Program Files\Git\cmd\git.exe')
    if node=='AQUA3060':git=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
    else:p.need(sys.version_info[:3]==(3,13,17)and Path(sys.base_prefix).resolve()==Path(r'C:\Projects\nmsdk-axone-tools\python313-3.13.17').resolve(),'private_python')
    os.environ.update(GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false',
        GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never');os.environ['PATH']=str(git.parent)+';'+os.environ.get('PATH','')
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,supported_specification
    from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory
    from Scripts.StructTrain.AxoneTimeLearner.main_execution_budget import OutputBudgetGuard,validate_limits
    from Scripts.StructTrain.AxoneTimeLearner.main_evaluation_claim import primary_identity
    from Scripts.StructTrain.AxoneTimeLearner import native_input_bundle as bundled
    data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data').resolve(strict=True)
    # The coordinator establishes the peer's temporary E: alias before starting
    # any owned worker; C++ sees the same literal archive path on every host.
    own=Path(__file__).parent;seal=load('peer_main_archive',own/'Seal-Server15Attempt.py')
    numerical_reader=seal
    if node=='AQUA3060':seal.root_identity(data,'7d37d9df-beda-4bdd-9cc2-7068e364f154')
    else:
        from shared_archive_reader import SharedArchiveReader
        guard=load('peer_main_shared_guard',source/'Scripts/StructTrain/AxoneTimeLearner/Run-AxoneMetadataWorker.py').verify_shared_volume
        numerical_reader=SharedArchiveReader(data,guard,seal)
    context=q.load('main_peers',node,data,value['metadata_pointer'])
    q.numerical_admission(context,data,value['numerical_admission_pointer'],numerical_reader)
    record=value['condition_record'];raw=q.member(source,record['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
    p.need(p.reference_record(raw,record['workspace_path'])==record,'frozen_original_condition');original=json.loads(raw)
    declaration=read(q.reference(data,value['execution_declaration']));review=read(q.reference(data,value['technical_review']))
    original_plan=read(source/(p.BASE+'P6/main-matrix-26x10-v1/plan.json'));first=p.original_plan_valid(original_plan)[0]['condition_ids']
    p.contract_valid(value,original,declaration,review,first);p.need(value['execution_node']==node,'contract_actual_node')
    p.need(value['runtime_fingerprint']==context['runtime']['runtime_fingerprint'],'actual_runtime_fingerprint')
    limits=value['execution_limits'];validate_limits(limits)
    for r in value['producer_records']:
        raw=(own/Path(r['workspace_path']).name).read_bytes().replace(b'\r\n',b'\n')
        p.need(len(raw)==r['canonical_lf_bytes']and hashlib.sha256(raw).hexdigest()==r['canonical_lf_sha256'],'published_execution_producer')
    claim_path=q.reference(data,value['primary_claim']);claim=read(claim_path);key,identity=primary_identity(original['id'],original['training_binding'])
    p.need(claim['kind']=='axone_main_evaluation_dispatch_claim'and claim['claim_key']==key and claim['primary_identity']==identity and
        claim['attempt_id']==value['attempt_id']and claim['root_commit_at_dispatch']==p.ROOT and claim['expiry_releases_claim']is False,'unchanged_permanent_primary_identity')
    ticket_path=q.reference(data,value['capacity_ticket']);ticket=read(ticket_path)
    p.need(ticket['kind']=='axone_main_disk_reservation'and ticket['attempt_id']==value['attempt_id']and ticket['case_id']==original['id']and
        ticket['root_commit']==value['producer_root_commit']and ticket['purpose']=='native'and ticket['reserved_bytes']>=limits['maximum_primary_bytes']+GIB and
        ticket['storage_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154'and ticket['volume_serial']=='CC129017','central_capacity_ticket')
    handoff=read(q.reference(data,value['legacy_handoff']))
    p.need(handoff['kind']=='axone_peer_main_exclusive_legacy_handoff'and handoff['complete']is True and
        handoff['legacy_waiter_terminal']is True and handoff['original_group_jobs_closed']is True and handoff['legacy_claims_released']is False,'verified_legacy_handoff')
    local=a.local_data.resolve(strict=True);p.need(local.is_relative_to(Path(r'C:\Projects\nmsdk-axone-staging').resolve(strict=True)),'private_local_stage')
    runtime=local/'Runtime'/original['id'];output=local/'NativeChecks'/value['attempt_id'];p.need(not output.exists()and inventory(runtime)==context['files'],'never_started_native')
    closure=source_closure(source);p.need(closure==context['runtime']['source_closure'],'unchanged_compiled_source')
    def admission():return group.admit(a.native_group_ticket.resolve(strict=True),source_root=source,source_root_commit=p.ROOT,data_root=local,
        archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',runtime=runtime,protocol=source/group.INDEX,selected_test_id=value['expected_test_ids'][0],
        output=output,memory_bytes=limits['maximum_memory_bytes'],wall_seconds=limits['maximum_wall_seconds'])
    admitted=admission();p.need(admitted['case_id']==original['id'],'exact_live_owned_slot')
    manifest_path=a.runtime_manifest.resolve(strict=True);manifest=read(manifest_path)
    p.need(manifest_path.is_relative_to(local)and manifest['source_closure']==closure and manifest['runtime_fingerprint']==value['runtime_fingerprint']and
        Path(manifest['executable']['path']).parent==runtime,'prepared_private_manifest')
    inputs=[];aliases=[]
    for r in original['external_data_inputs']:
        canonical=Path(r['path']).resolve(strict=True)
        p.need(q.record(canonical)=={k:r[k]for k in('bytes','sha256')},'original_external_input_bytes')
        aliases.append(dict(name=r['name'],declared_path=r['path'],captured_path=str(canonical),bytes=r['bytes'],sha256=r['sha256']))
        inputs.append(dict(r,path=str(canonical)))
    inputs.extend(admitted['external_data_inputs'])
    for name,path in [('peer_capacity_ticket',ticket_path),('peer_primary_claim',claim_path),('peer_dispatch_contract',contract_path),
        ('peer_runtime_manifest',manifest_path),('peer_execution_declaration',q.reference(data,value['execution_declaration'])),
        ('peer_technical_review',q.reference(data,value['technical_review'])),('peer_legacy_handoff',q.reference(data,value['legacy_handoff'])),('peer_bin_publication',publication)]:
        inputs.append(dict(name=name,path=str(path),**q.record(path)))
    bundled.validate_rows(inputs)
    # This result uses the existing generic native-gate schema. Its actual
    # external supervisor and execution node are separately captured below;
    # no frozen Run-Server15NativeGate.py execution is claimed.
    output.mkdir(parents=True);result=dict(kind='axone_server15_native_gate',schema_version=1,source_commit=p.ROOT,compiled_root_commit=p.ROOT,
        producer_root_commit=value['producer_root_commit'],execution_node=node,execution_profile=p.PROFILE,partition='all',
        selected_test_id=value['expected_test_ids'][0],archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',scientific_verdict=None,
        complete=False,native_checks_passed=False,expected_cases=1,models_executed=False,training_repeated=False,
        original_g00_repeated=False,frozen_generic_supervisor_executed=False)
    try:
        write(claim_path.with_suffix('.started.json'),dict(kind='axone_peer_main_first_native_start',attempt_id=value['attempt_id'],execution_node=node,
            contract=q.record(contract_path),binding=admitted['worker_binding']))
        write(output/'runtime.json',manifest);write(output/'runtime-files-before.json',context['files']);write(output/'native-group-admission-before.json',admitted)
        write(output/'source-input-paths.json',dict(kind='axone_peer_main_input_path_resolution',rows=aliases,
            literal_cpp_archive_root=r'E:\Nmsdk-AxoneTimeLearner-Data',resolved_archive_root=str(data),input_bytes_modified=False))
        shutil.copy2(contract_path,output/'peer-dispatch-contract.json');shutil.copy2(source/record['workspace_path'],output/'main-condition.json')
        shutil.copy2(publication,output/'peer-bin-publication.json');shutil.copy2(contract_path.parent/'index.json',output/'peer-group-contract.json')
        write(output/'auxiliary-execution-producer.json',dict(producer_root_commit=value['producer_root_commit'],source_records=value['producer_records'],
            scientific_cpp_changed=False,original_g00_repeated=False))
        recipe=read(source/(p.BASE+'protocols/P6-main-axone-evaluation-v3.json'))
        recipe.update(source_records=context['recipe']['source_records'],compiled_root_commit=p.ROOT,execution_profile=p.PROFILE,
            auxiliary_execution_producer=True,condition_bytes_unchanged=True)
        write(output/'source-protocol.json',recipe)
        bundle=output/'peer-inputs.bundle.json';declaration=bundled.create(inputs,bundle);before=bundled.verify(bundle,expected_rows=inputs)
        write(output/'input-bundle-before.json',before)
        spec=dict(kind='timelearner_native_test_gate',schema_version=8,runtime_manifest=str(output/'runtime.json'),source_root=str(source),
            expected_test_ids=value['expected_test_ids'],maximum_wall_seconds=limits['maximum_wall_seconds'],asan_options='',
            cooperative_runtime_capture=True,process_limits=dict(memory_bytes=limits['maximum_memory_bytes'],maximum_processes=8),
            worker_lock=admitted['slot_lock'],artifact_directories={},data_inputs=[declaration])
        p.need(supported_specification(spec),'supported_bounded_backend');write(output/'gate-specification.json',spec)
        guard=OutputBudgetGuard(output,output/'resource-cancel.json',limits);write(output/'resource-preflight.json',guard.preflight())
        result['models_executed']=None;gate=run_native_gate(output/'gate-specification.json',output/'native-gate',monitor=guard,cancel_file=output/'resource-cancel.json')
        p.need(admission()==admitted,'live_owned_binding_changed');write(output/'native-group-admission-after.json',admitted)
        after=bundled.verify(bundle,expected_rows=inputs);p.need(after==before,'all_input_bytes_changed');write(output/'input-bundle-after.json',after)
        p.need(inventory(runtime)==inventory(context['base'])==context['files']and source_closure(source)==closure,'compiled_inputs_changed')
        write(output/'runtime-files-after.json',context['files']);process=read(output/'native-gate/process/result.json')
        passed=gate.get('validity')=='valid'and gate.get('assertion_status')=='passed'
        result.update(complete=True,gate=gate,runtime_fingerprint=manifest['runtime_fingerprint'],native_checks_passed=passed,
            models_executed=True if passed else(False if not process['child_resumed']else None))
    except Exception:result['error']=traceback.format_exc()
    write(output/'result.json',result);return 0 if result['native_checks_passed']else 1

if __name__=='__main__':raise SystemExit(main())
