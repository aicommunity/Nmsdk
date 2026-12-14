"""Wait for the existing541 actor, preserve its outcome and publish on .15E.

No Native, models, compiler, retry, new training claim or capacity reservation.
Closed negative outcomes and incomplete provenance are retained explicitly.
"""
import copy
import importlib.util
import os
from pathlib import Path
import shutil
import sys
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer542-source-01'
spec=importlib.util.spec_from_file_location('P8_peer542_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
spec=importlib.util.spec_from_file_location('P8_peer542_transport',OWN/'p8_peer_closed_transport.py')
transport=importlib.util.module_from_spec(spec);sys.modules[spec.name]=transport;spec.loader.exec_module(transport)
PeerControl,load=support.PeerControl,support.load
need,read,record,ref,save,natural=(getattr(transport,n) for n in ('need','read','record','ref','save','natural'))
SDK=support.SDK;MIB,GIB=support.MIB,support.GIB
PRIMARY=C/'p8-peer541-ryzen7-5825u-01'
SOURCE541='b0a66e59586232e873ff528879006a0fbfc07d26'
BIN541='bb4ca727284137eba8542b97131de988a144ca93'
CASE='p8s_span50_r01_same_o7_uniform_managed_seq'
ATTEMPT='p8-traincal541-n14-span50-r01-seq-01'
PHYSICAL='88446329c280f6cb0e7c41889cef9b824184d49ebcf36f1be1851d7a524b1591'
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
ID='AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration'
POLICY=dict(kind='axone_P8_peer542_closed_span50_publication',schema_version=1,node='RYZEN7-5825U',
    actual_parent_root=SOURCE541,actual_parent_bin=BIN541,case_id=CASE,attempt_id=ATTEMPT,physical_execution_sha256=PHYSICAL,
    expected_runtime_fingerprint=FP,native_ID=ID,
    expected_owner=dict(pid=19784,creation_filetime='134414188900277007',job='Local\\AxoneWorker-f34baf29-6b8e-46fb-813b-69572e2d2bc8'),
    expected_Native=dict(pid=23484,creation_filetime='134414189054514337',job='Local\\TimeLearner-40efce3f-7226-49dc-9be4-e2bdf0fc1b7d'),
    owner_limits=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=118800),
    native_limits=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=108000),
    central_attempt_relative='NativeChecks/'+ATTEMPT,maximum_primary_bytes=8*GIB,maximum_files=50000,
    maximum_wait_seconds=118800,closed_control_helper_checks=5,
    Native_allowed=False,models_allowed=False,compiler_allowed=False,new_claims_allowed=False,new_reservations_allowed=False,
    positive_and_closed_negative_outcomes_retained=True,scientific_reading_attested=False,full_P8_accepted=False,
    limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=122400))
ctx=PeerControl(542,Path(__file__),POLICY,source_files=5)


def qualify_helpers():
    """Use accepted closed537 metadata; do not execute or copy that model."""
    directory=C/'p8-peer537-ryzen7-5825u-01'
    subjects=[(directory/'owned-job',dict(pid=1140,creation_filetime='134414156533471474',
        job='Local\\AxoneWorker-eddffd31-67fc-4474-b2e3-f4c607b82286'),dict(memory_bytes=4*GIB,maximum_processes=16,maximum_wall_seconds=5400)),
        (directory/'native-gate/process',dict(pid=7312,creation_filetime='134414156670663827',
        job='Local\\TimeLearner-70a3691c-b790-4bae-ae13-2194093686eb'),dict(memory_bytes=2*GIB,maximum_processes=8,maximum_wall_seconds=3600))]
    accepted=[]
    for path,expected,limits in subjects:
        value=transport.closed_actor(path,expected,limits);need(value['natural_success'] is True and value['reported_peak_within_budget'] is True,
            'accepted_closed_actual_actor');accepted.append(dict(identity=value['identity'],closed=ref(path/'result.json')))
    faults=[];path,expected,limits=subjects[1]
    for label,changed,other in [('pid',dict(expected,pid=expected['pid']+1),limits),
        ('creation',dict(expected,creation_filetime=str(int(expected['creation_filetime'])+1)),limits),
        ('wall',expected,dict(limits,maximum_wall_seconds=limits['maximum_wall_seconds']-1))]:
        try:transport.closed_actor(path,changed,other)
        except ValueError as error:faults.append(dict(field=label,rejected=True,reason=str(error)))
        else:raise ValueError('p8_peer542_changed_actor_metadata_accepted_'+label)
    need(len(accepted)+len(faults)==5,'five_real_metadata_checks')
    save(ctx.out/'closed-control-helper-checks.json',dict(complete=True,positive_actors=accepted,negative_controls=faults,
        models_executed=False,Native_replayed=False))


def evidence(parent,own,root):
    admission,condition,case_path,receiver,claim=parent.basis(root,own,claim_absent=False)
    owner=transport.closed_actor(PRIMARY/'owned-job',POLICY['expected_owner'],POLICY['owner_limits'])
    need(owner['result']==read(PRIMARY/'owner.json'),'same_whole_closed_owner_receipt')
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
    entry=C/'run-span50-peer-traincal541.py';request=owner['request']
    need(request['arguments']==['--worker'] and request['entry']==file_record(entry),'actual_declared_owner_entry')
    manifest=read(PRIMARY/'runtime.json');verify_runtime(manifest);closure=source_closure(SDK)
    need(closure==manifest['source_closure'] and len(closure)==8 and closure['root']['head']==support.SDK_ROOT and
        runtime_content_identity(manifest)==manifest['runtime_identity'] and digest_json(manifest['runtime_identity'])==FP and
        manifest['runtime_fingerprint']==FP,'exact_unchanged_scientific_runtime_and_clean_SDK')
    result=read(PRIMARY/'result.json')
    need(result['kind']=='axone_windows_peer_p8_traincal_native_gate' and result['schema_version']==1 and
        result['case_id']==CASE and result['attempt_id']==ATTEMPT and result['execution_node']==ctx.node and
        result['selected_test_id']==ID and result['producer_root']==SOURCE541 and result['producer_bin']==BIN541 and
        result['finished'] is True and (result['complete'] is True or bool(result.get('error'))),'declared_terminal_case_outcome')
    need(result['independent_Test_executed'] is result['Train25_reexecuted'] is result['compiler_executed'] is
        result['scientific_reading_complete'] is result['full_P8_accepted'] is False,'no_unearned_scientific_scope')
    issues=[];native=None;known=[];other=[];gate=None;module_bytes_checked=False
    try:
        specification=read(PRIMARY/'gate-specification.json');first=read(PRIMARY/'first-native-claim.json')
        need(record(claim)==record(PRIMARY/'first-native-claim.json') and first['producer_root']==SOURCE541 and first['producer_bin']==BIN541 and
            first['case_id']==CASE and first['attempt_id']==ATTEMPT and first['physical_execution_sha256']==PHYSICAL and
            first['runtime_fingerprint']==FP and first['capacity_admission']==admission['central_capacity_admission'] and
            first['data_inputs']==specification['data_inputs'] and len(first['data_inputs'])==2 and
            first['automatic_native_retry_allowed'] is first['independent_Test_available_to_training'] is False,'one_original_claim_and_real_quantity')
        need(specification['schema_version']==8 and specification['expected_test_ids']==[ID] and specification['maximum_wall_seconds']==108000 and
            specification['cooperative_runtime_capture'] is True and specification['artifact_directories']=={} and
            specification['process_limits']==dict(memory_bytes=6*GIB,maximum_processes=16),'exact_two_input_scientific_gate')
        for row in specification['data_inputs']:need(record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'private_inputs_unchanged')
        native=transport.closed_actor(PRIMARY/'native-gate/process',POLICY['expected_Native'],POLICY['native_limits'])
        need(native['request']['runtime']==manifest and native['request']['arguments']==['--gtest_filter='+ID,
            '--gtest_output=xml:'+str(PRIMARY/'native-gate/native.xml'),'--timelearner-capture-directory',str(PRIMARY/'native-gate/process')],
            'actual_native_request_and_runtime')
        gate=read(PRIMARY/'native-gate/result.json')
        need(gate==result['gate'] and native['result']==result['native_process'] and
            audit_junit(PRIMARY/'native-gate/native.xml',[ID],full_names=True)==gate['inventory'],'one_actual_passing_or_failed_JUnit_body')
        before,after=[read(PRIMARY/'native-gate'/n) for n in ('data-inputs-before.json','data-inputs-after.json')]
        need(before==after and before['source_bytes_unchanged'] is before['staged_bytes_unchanged'] is True,'actual_source_and_staged_inputs_unchanged')
        process=PRIMARY/'native-gate/process';identity=native['identity']
        ready=dict(kind='native_runtime_capture_ready',schema_version=2,pid=identity['pid'],creation_filetime=identity['creation_filetime'])
        need(read(process/'capture-ready.json')==ready and read(process/'capture-ack.json')==dict(ready,kind='native_runtime_capture_ack'),
            'actual_late_kernel_bound_capture')
        mappings,boundary=read(process/'loaded-files.json'),read(process/'boundary-loaded-files.json')
        need(type(mappings) is list and type(boundary) is list and len(mappings)==native['result']['observed_module_files'] and
            1<=len(boundary)<=len(mappings)<=128 and read(process/'partial-loaded-files.json')==mappings,'actual_closed_mapping_roster')
        declared={Path(v['path']).name.casefold():v for v in [manifest['executable'],*manifest['resolved_libraries']]}
        for row in mappings:
            need(file_record(Path(row['path']))==row,'actual_mapped_bytes_on_origin_peer');key=Path(row['path']).name.casefold()
            if key in declared:
                need(os.path.samefile(row['path'],declared[key]['path']) and row['size']==declared[key]['size'] and
                    row['sha256']==declared[key]['sha256'],'loaded_private_declared_code_bytes');known.append(row)
            else:other.append(row)
        module_bytes_checked=True
        need(all(row in mappings for row in boundary) and any(os.path.samefile(row['path'],manifest['executable']['path']) for row in boundary),
            'actual_boundary_subset_and_executable')
        need(native['result']['cooperative_capture']=='completed' and native['result']['runtime_provenance']=='loaded_files_captured',
            'complete_native_capture_provenance')
        guard=result['resource_report'];preflight=read(PRIMARY/'resource-preflight.json')
        need(guard['stop_requested'] is False and guard['process_termination_performed_by_this_guard'] is False and
            guard['limits']['maximum_wall_seconds']==108000 and guard['wall_ownership']['actual_Native_wall_seconds']==108000 and
            guard['wall_ownership']['legacy_constructor_wall_projection']==86400 and preflight['own_peer_host_slots_held'] is True and
            preflight['central15_Native_lock_acquired'] is False,'actual_declared_guard_and_host_admission')
    except Exception:issues.append(dict(scope='native_provenance',error=traceback.format_exc()))
    positive=(not issues and owner['natural_success'] and owner['reported_peak_within_budget'] and native is not None and
        native['natural_success'] and native['reported_peak_within_budget'] and gate['validity']=='valid' and gate['assertion_status']=='passed' and
        result['complete'] is result['native_checks_passed'] is True)
    return dict(case_result=ref(PRIMARY/'result.json'),actual_case_complete=result['complete'],actual_native_checks_passed=result['native_checks_passed'],
        reported_models_executed=result['models_executed'],actual_closed_owner=owner,actual_closed_Native=native,
        provenance_issues=issues,positive_closed_Native_evidence_complete=positive,runtime_manifest=ref(PRIMARY/'runtime.json'),
        runtime_fingerprint=FP,source_closure=closure,actual_known_code_mappings=known,other_actual_peer_mappings=other,
        peer_module_bytes_checked_at_publication=module_bytes_checked,mappings_are_point_in_time_or_poll_set_not_lifetime_closure=True,
        original_first_claim_present=claim.is_file(),original_first_claim_directory_present=claim.parent.exists(),
        original_first_claim=ref(claim) if claim.is_file() else None,capacity_admission=admission['central_capacity_admission'],
        independent_TrainCal_reading_complete=False,scientific_verdict=None)


def worker():
    state=dict(complete=False,finished=False,Native_executed=False,models_executed=False,compiler_executed=False,
        new_claims_created=False,new_reservations_created=False,scientific_reading_attested=False,full_P8_accepted=False)
    try:
        own,p=ctx.declaration();qualify_helpers()
        parent_own=C/'p8-peer541-source-01';path=parent_own/'run-span50-peer-traincal541.py'
        need(path.read_bytes()==ctx.blob(parent_own/'git-receiver',SOURCE541,
            'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-peer541/run-span50-peer-traincal541.py') and
            path.read_bytes()==(C/path.name).read_bytes(),'actual_original541_entry')
        parent=load('P8_peer542_actual541',path);parent.ctx.out=ctx.out/'parent-source-reading';parent.ctx.out.mkdir(exist_ok=False)
        parent_source,_=parent.ctx.declaration();need(parent_source['root_commit']==SOURCE541 and parent_source['bin_commit']==BIN541,'original_source_pair')
        observed=transport.wait_owner(PRIMARY,p['expected_owner'],p['maximum_wait_seconds']);save(ctx.out/'actual-owner-wait.json',observed)
        root=parent.shared_root();checked=evidence(parent,parent_source,root);save(ctx.out/'closed-peer-evidence.json',checked)
        rows,total=transport.inventory(PRIMARY,p['maximum_primary_bytes'],p['maximum_files']);target=root/p['central_attempt_relative']
        need(not target.exists() and shutil.disk_usage(root).free>=8*GIB,'fresh_central_attempt_and_space')
        target.mkdir(exist_ok=False)
        for name,value in rows.items():transport.copy_new(PRIMARY/name,target/name,value)
        context=target/'execution-context';context.mkdir(exist_ok=False)
        for row in parent_source['files']:
            transport.copy_new(parent_own/row['name'],context/row['name'],{k:row[k] for k in ('bytes','sha256')})
        for name in ('source.json','protocol.json','source-packet-verification.json'):
            transport.copy_new(parent_own/name,context/name,record(parent_own/name))
        need(transport.inventory(PRIMARY,p['maximum_primary_bytes'],p['maximum_files'])==(rows,total),'entire_original_attempt_unchanged_after_copy')
        save(target/'peer-transport542.json',dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],execution_node=ctx.node,
            origin=str(PRIMARY),authoritative_destination=str(D/p['central_attempt_relative']),files=rows,total_origin_bytes=total,evidence=checked,
            original_541_source=parent_source,positive_and_closed_negative_outcomes_retained=True,
            Native_replayed=False,new_claims_created=False,new_reservations_created=False,scientific_reading_attested=False,full_P8_accepted=False))
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],central_attempt_relative=p['central_attempt_relative'],
            transport=ref(target/'peer-transport542.json'),origin_files=len(rows),origin_bytes=total,
            positive_closed_Native_evidence_complete=checked['positive_closed_Native_evidence_complete'],
            central_seal_quantity_and_independent_TrainCal_reading_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(ctx.out/'verification.json',state);return 0 if state['complete'] else 1


def publish_closed_controller():
    value=read(ctx.out/'verification.json');owner=read(ctx.out/'owner.json')
    need(value['complete'] is True and natural(owner) and owner==read(ctx.job/'result.json'),'closed_publication_worker')
    parent_root=load('P8_peer542_root_lookup',C/'p8-peer541-source-01/run-span50-peer-traincal541.py')
    parent_root.ctx.out=ctx.out # Only error receipts would be written here.
    root=parent_root.shared_root();target=root/value['central_attempt_relative']/'publication542';target.mkdir(exist_ok=False)
    rows,total=transport.inventory(ctx.out,16*MIB,512)
    for name,expected in rows.items():need(expected['bytes']<=8*MIB,'bounded_closed_receipt');transport.copy_new(ctx.out/name,target/name,expected)
    context=target/'execution-context';context.mkdir(exist_ok=False);source=read(OWN/'source.json')
    for name in [r['name'] for r in source['files']]+['source.json','protocol.json','source-packet-verification.json']:
        transport.copy_new(OWN/name,context/name,record(OWN/name))
    save(target/'closed-publication.json',dict(complete=True,origin_node=ctx.node,origin=str(ctx.out),files=rows,total_bytes=total,
        producer_root=value['producer_root'],producer_bin=value['producer_bin'],actual_closed_publication_worker=owner,
        Native_executed=False,models_executed=False,central_sealing_quantity_and_independent_reading_still_required=True))


def main():
    if sys.argv[1:]==['--worker']:return worker()
    result=ctx.run()
    if result==0:publish_closed_controller()
    return result


if __name__=='__main__':raise SystemExit(main())
