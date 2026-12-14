"""Read the actual closed peer control and consolidate its bytes on .15E.

No Native, models, compiler, numerical verdict or new physical claim. The
reserved583 quantity is settled later on .15 after native archive verification.
"""
import hashlib
import importlib.util
import os
from pathlib import Path
import shutil
import sys
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer585-source-01'
spec=importlib.util.spec_from_file_location('P8_peer585_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
PeerControl,need,record,ref,read,save,load,natural=(getattr(support,n) for n in ('PeerControl','need','record','ref','read','save','load','natural'))
SDK=support.SDK;MIB,GIB=support.MIB,support.GIB
PRIMARY=C/'p8-peer584-minipc-01'
SOURCE584='ea53633717736f6a80efce200b23e29ba20b82a3'
BIN584='0830e82894284a06bc2288e8ca9a4b28e9761e1f'
FP='cb47f8bd8284d0caa4bdee910d8376e772e2faf8ed5ce9516aad489bd052c439'
ID='AxoneP8PeerNumericalControl.ImportsAcceptedFrozenModelAndCapturesFirstTargetWithoutTraining'
ATTEMPT='p8-peer-numeric584-n8-span25-r01-01'
POLICY=dict(kind='axone_P8_peer585_closed_control_publication',schema_version=1,node='MINIPC',
    actual_parent_root=SOURCE584,actual_parent_bin=BIN584,expected_runtime_fingerprint=FP,native_ID=ID,
    expected_owner=dict(pid=5648,creation_filetime='134414569776141774',job='Local\\AxoneWorker-5a947d4c-a4fe-4b2b-abe7-aeeb4c7b49c5'),
    expected_Native=dict(pid=3920,creation_filetime='134414569909131519',job='Local\\TimeLearner-037a572a-4441-4403-a6ef-fb0e9486a7cf'),
    central_attempt_relative='NativeChecks/'+ATTEMPT,maximum_primary_bytes=512*MIB,maximum_files=4000,
    Native_allowed=False,models_allowed=False,compiler_allowed=False,new_claims_allowed=False,
    numerical_equivalence_attested=False,scientific_dispatch_admitted=False,full_P8_accepted=False,
    limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800))
ctx=PeerControl(585,Path(__file__),POLICY,source_files=4)


def actor(directory,expected,*,memory,processes,wall):
    closed,identity,request=[read(directory/n) for n in ('result.json','owned-process.json','request.json')]
    need(natural(closed) and identity['pid']==expected['pid'] and identity['creation_filetime']==
        closed['process_times']['creation_filetime']==expected['creation_filetime'] and
        int(closed['process_times']['exit_filetime'])>int(expected['creation_filetime']) and
        identity['job_name']==request['job_name']==closed['job_name']==expected['job'] and
        identity['suspended_until_limits_applied'] is True,'actual_closed_bound_actor')
    need(request['memory_bytes']==memory and request['maximum_processes']==processes and
        request['maximum_wall_seconds']==wall,'exact_actual_request')
    for name in ('limits-before-exec.json','limits-after.json'):
        value=read(directory/name);need(value['flags']==8712 and value['memory_bytes']==memory and
            value['maximum_processes']==processes and value['peak_job_memory_bytes']<=memory,'actual_kernel_limits')
    return closed,identity,request


def inventory(root,*,maximum=512*MIB,maximum_files=4000):
    rows={};total=0
    need(root.is_dir() and not root.is_symlink() and not root.is_junction(),'private_directory')
    for path in sorted(root.rglob('*')):
        need(not path.is_symlink() and not path.is_junction(),'no_reparse_member')
        if not path.is_file():continue
        value=record(path);rows[path.relative_to(root).as_posix()]=value;total+=value['bytes']
        need(total<=maximum and len(rows)<=maximum_files,'bounded_full_inventory')
    need(rows,'nonempty_inventory');return rows,total


def copy_new(source,target,expected):
    need(record(source)==expected,'source_bytes_before_copy');target.parent.mkdir(parents=True,exist_ok=True)
    with source.open('rb') as src,target.open('xb') as dest:
        shutil.copyfileobj(src,dest,1024**2);dest.flush();os.fsync(dest.fileno())
    need(record(source)==record(target)==expected,'exact_immutable_copy')


def worker():
    state=dict(complete=False,finished=False,Native_executed=False,models_executed=False,compiler_executed=False,
        new_claims_created=False,numerical_equivalence_attested=False,scientific_dispatch_admitted=False,full_P8_accepted=False)
    try:
        own,p=ctx.declaration();parent_own=C/'p8-peer584-source-01';path=parent_own/'run-minipc-numerical584.py'
        need(path.read_bytes()==ctx.blob(parent_own/'git-receiver',SOURCE584,
            'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-peer584/run-minipc-numerical584.py') and
            path.read_bytes()==(C/path.name).read_bytes(),'actual_original584_entry')
        parent=load('P8_peer585_actual584',path)
        parent.ctx.out=ctx.out/'parent-source-reading';parent.ctx.out.mkdir(exist_ok=False)
        parent_source,_=parent.ctx.declaration()
        need(parent_source['root_commit']==SOURCE584 and parent_source['bin_commit']==BIN584,'actual_producer_pair')
        root=parent.shared_root();config,admitted,old,claim=parent.basis(root,parent_source,claim_absent=False)
        owner,owner_id,_=actor(PRIMARY/'owned-job',p['expected_owner'],memory=4*GIB,processes=16,wall=5400)
        native,native_id,request=actor(PRIMARY/'native-gate/process',p['expected_Native'],memory=2*GIB,processes=8,wall=3600)
        need(owner==read(PRIMARY/'owner.json'),'same_natural_whole_owner_closure')
        result=read(PRIMARY/'result.json');specification=read(PRIMARY/'gate-specification.json');manifest=read(PRIMARY/'runtime.json')
        fixtures=parent.qualified_fixture()
        need(manifest['compiled_fixture_context']==fixtures,'same_qualified_fixture_context')
        need(result['kind']=='axone_windows_peer_p8_numerical_control_native_gate' and
            result['complete'] is result['finished'] is result['native_checks_passed'] is result['native_launch_consumed'] is
            result['models_executed'] is True and result['native_process']==native and
            result['producer_root']==SOURCE584 and result['producer_bin']==BIN584,'actual_successful_first_control')
        for key in ('Train_executed','Cal_executed','threshold_selected','compiler_executed','whole_scientific_Test_replayed',
            'numerical_equivalence_attested','scientific_dispatch_admitted','full_P8_accepted'):
            need(result[key] is False,'no_unearned_scope_'+key)
        from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
        verify_runtime(manifest);closure=source_closure(SDK)
        need(closure==manifest['source_closure']==old['source_closure'] and len(closure)==8 and
            manifest['build_flags']==old['build_flags'] and runtime_content_identity(manifest)==old['runtime_identity']==manifest['runtime_identity'] and
            digest_json(manifest['runtime_identity'])==manifest['runtime_fingerprint']==FP,'exact_clean_SDK_and_content_identity')
        need(request['runtime']==manifest and request['arguments']==['--gtest_filter='+ID,
            '--gtest_output=xml:'+str(PRIMARY/'native-gate/native.xml'),'--timelearner-capture-directory',str(PRIMARY/'native-gate/process')],
            'exact_actual_Native_arguments')
        need(specification['schema_version']==8 and specification['expected_test_ids']==[ID] and specification['maximum_wall_seconds']==3600 and
            specification['artifact_directories']=={} and specification['cooperative_runtime_capture'] is True and
            specification['process_limits']==dict(memory_bytes=2*GIB,maximum_processes=8),'exact_declared_gate')
        gate=read(PRIMARY/'native-gate/result.json')
        need(gate==result['gate'] and gate['validity']=='valid' and gate['assertion_status']=='passed' and
            audit_junit(PRIMARY/'native-gate/native.xml',[ID],full_names=True)==gate['inventory'] and
            native['cooperative_capture']=='completed' and native['runtime_provenance']=='loaded_files_captured','one_passing_captured_body')
        first=read(claim);need(record(claim)==record(PRIMARY/'first-native-claim.json') and result['first_claim_record']==ref(claim) and
            first['producer_root']==SOURCE584 and first['producer_bin']==BIN584 and first['runtime_fingerprint']==FP and
            first['physical_execution_sha256']==config['physical_execution_sha256']==result['physical_execution_sha256'] and
            first['private_data_inputs']==specification['data_inputs'] and first['original_inputs']==config['original_inputs'] and
            first['capacity_admission']==admitted['capacity_admission'],'one_unchanged_consumed_claim')
        for row in specification['data_inputs']:need(record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'actual_immutable_private_inputs')
        before,after=[read(PRIMARY/'native-gate'/n) for n in ('data-inputs-before.json','data-inputs-after.json')]
        need(before==after and before['source_bytes_unchanged'] is before['staged_bytes_unchanged'] is True,'actual_staged_and_source_inputs_unchanged')
        process=PRIMARY/'native-gate/process'
        ready=dict(kind='native_runtime_capture_ready',schema_version=2,pid=native_id['pid'],creation_filetime=native_id['creation_filetime'])
        need(read(process/'capture-ready.json')==ready and read(process/'capture-ack.json')==dict(ready,kind='native_runtime_capture_ack'),
            'actual_late_kernel_bound_capture')
        mappings,boundary=read(process/'loaded-files.json'),read(process/'boundary-loaded-files.json')
        need(type(mappings) is list and type(boundary) is list and len(mappings)==native['observed_module_files'] and
            1<=len(boundary)<=len(mappings)<=128 and read(process/'partial-loaded-files.json')==mappings,'actual_closed_mapping_roster')
        declared={Path(v['path']).name.casefold():v for v in [manifest['executable'],*manifest['resolved_libraries']]};known=[];other=[]
        for row in mappings:
            need(file_record(Path(row['path']))==row,'actual_peer_mapped_file_bytes');key=Path(row['path']).name.casefold()
            if key in declared:
                need(os.path.samefile(row['path'],declared[key]['path']) and row['size']==declared[key]['size'] and
                    row['sha256']==declared[key]['sha256'],'loaded_private_declared_code');known.append(row)
            else:other.append(row)
        need(all(row in mappings for row in boundary) and any(os.path.samefile(row['path'],manifest['executable']['path']) for row in boundary),
            'actual_boundary_subset_and_executable')
        guard=result['resource_report'];preflight=read(PRIMARY/'resource-preflight.json')
        need(guard['stop_requested'] is False and guard['process_termination_performed_by_this_guard'] is False and
            guard['limits']['maximum_primary_bytes']==512*MIB and guard['limits']['maximum_log_bytes']==64*MIB and
            preflight['own_peer_host_slots_held'] is True and preflight['central_15_Native_lock_acquired'] is False,'actual_peer_guard_and_slots')
        rows,total=inventory(PRIMARY);target=root/p['central_attempt_relative']
        need(not target.exists() and shutil.disk_usage(root).free>=GIB,'fresh_central_attempt_and_space')
        target.mkdir(exist_ok=False)
        for name,value in rows.items():copy_new(PRIMARY/name,target/name,value)
        context=target/'execution-context';context.mkdir(exist_ok=False);source_rows=[]
        for row in parent_source['files']:
            expected={k:row[k] for k in ('bytes','sha256')};copy_new(parent_own/row['name'],context/row['name'],expected)
            source_rows.append(dict(name=row['name'],**expected))
        for name in ('source.json','protocol.json','source-packet-verification.json'):
            copy_new(parent_own/name,context/name,record(parent_own/name))
        raw=ctx.blob(parent_own/'git-receiver/Bin',BIN584,parent.CONFIG)
        need(len(raw)==config_record(config)['bytes'] and hashlib.sha256(raw).hexdigest()==config_record(config)['sha256'],
            'published_configuration_bytes')
        with (context/'configuration.json').open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
        need(inventory(PRIMARY)==(rows,total) and record(claim)==record(PRIMARY/'first-native-claim.json') and source_closure(SDK)==closure,
            'entire_original_attempt_unchanged_after_copy');verify_runtime(manifest)
        need(parent.qualified_fixture()==fixtures,'unchanged_compiled_fixture_after_copy')
        transported=dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],execution_node=ctx.node,
            origin=str(PRIMARY),authoritative_destination=str(D/p['central_attempt_relative']),files=rows,total_origin_bytes=total,
            original_584_result=ref(PRIMARY/'result.json'),actual_closed_owner=owner,actual_closed_Native=native,
            runtime_fingerprint=FP,source_closure=closure,actual_known_code_mappings=known,other_actual_peer_mappings=other,
            peer_mappings_verified_on_actual_peer=True,mappings_are_point_in_time_or_poll_set_not_lifetime_closure=True,
            numeric_equivalence_attested=False,scientific_dispatch_admitted=False,source_files=source_rows,
            central_capacity_ticket=admitted['capacity_admission']['ticket'],new_claims_created=False,Native_replayed=False)
        save(target/'peer-transport585.json',transported)
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            actual_closed_actors=2,actual_observed_module_files=len(mappings),origin_files=len(rows),origin_bytes=total,
            central_attempt_relative=p['central_attempt_relative'],transport=ref(target/'peer-transport585.json'),
            central_seal_and_quantity_and_independent_numerical_comparison_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(ctx.out/'verification.json',state);return 0 if state['complete'] else 1


def config_record(config):
    need(config['physical_execution_sha256']=='ed6cc69a2c436fd129c1559ac54be007f210760750dfce1a2f277661183bfce7','same_physical_control')
    return dict(bytes=7391,sha256='91454d8e7098f4e5d710e9da2cd30f73ca0d26773b9752e7c7639f7095c8d088')


def publish_closed_controller():
    """Only a small final receipt copy; all full inventories ran in the Job."""
    value=read(ctx.out/'verification.json');owner=read(ctx.out/'owner.json')
    need(value['complete'] is True and natural(owner) and owner==read(ctx.job/'result.json'),'actual_closed_publication_worker')
    root=None
    for candidate in (r'Y:\Nmsdk-AxoneTimeLearner-Data',r'\\10.245.1.15\E\Nmsdk-AxoneTimeLearner-Data'):
        candidate=Path(candidate)
        try:
            if record(candidate/'archive.root.json')==dict(bytes=417,sha256='0a116b89ea17f8a716f306960a3f6eb8f2945cb3a4a5281dca43c5caa731f7b4'):
                root=candidate;break
        except OSError:continue
    need(root is not None,'identified_central_archive_for_closed_receipts')
    target=root/value['central_attempt_relative']/'publication585';target.mkdir(exist_ok=False)
    rows,total=inventory(ctx.out,maximum=8*MIB,maximum_files=256)
    for name,expected in rows.items():
        need(expected['bytes']<=MIB,'small_closed_receipt_only');copy_new(ctx.out/name,target/name,expected)
    save(target/'closed-publication.json',dict(complete=True,origin_node=ctx.node,origin=str(ctx.out),files=rows,total_bytes=total,
        producer_root=value['producer_root'],producer_bin=value['producer_bin'],actual_closed_publication_worker=owner,
        Native_executed=False,models_executed=False,central_sealing_and_quantity_and_numerical_comparison_still_required=True))


def main():
    if sys.argv[1:]==['--worker']:return worker()
    result=ctx.run()
    if result==0:publish_closed_controller()
    return result


if __name__=='__main__':raise SystemExit(main())
