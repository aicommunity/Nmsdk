"""Closed private Train/Cal publication with an explicit immutable case policy.

A single publisher instance per process; no Native execution or new claims.
The retained origin actor is observed, then copied without rewriting its bytes.
"""
import copy
import os
from pathlib import Path
import shutil
import sys
import time
import traceback


def configure(context, peer_support, closed_transport, policy):
    global ctx, support, transport, POLICY, C, D, OWN, PRIMARY, SOURCE, BIN, CASE, ATTEMPT, PHYSICAL, FP, ID
    global need, read, record, ref, save, natural, load, SDK, MIB, GIB
    ctx, support, transport, POLICY = context, peer_support, closed_transport, policy
    C, D, OWN = support.C, Path(r'E:\Nmsdk-AxoneTimeLearner-Data'), ctx.own
    PRIMARY = C / policy['parent_primary_directory']
    SOURCE, BIN = policy['actual_parent_root'], policy['actual_parent_bin']
    CASE, ATTEMPT, PHYSICAL = (policy[k] for k in ('case_id', 'attempt_id', 'physical_execution_sha256'))
    FP, ID = policy['expected_runtime_fingerprint'], policy['native_ID']
    need, read, record, ref, save, natural = (getattr(transport, n) for n in ('need', 'read', 'record', 'ref', 'save', 'natural'))
    load, SDK, MIB, GIB = support.load, support.SDK, support.MIB, support.GIB

def audit_first_claim(first, identity):
    """Check schema2's original live observation against retained actor files.

    The historical observation is never presented as a fresh live observation.
    Closure is established separately from the retained process/Job receipts.
    """
    need(first['kind']=='axone_P8_private_TrainCal_first_physical_claim' and
        first['schema_version']==POLICY['first_claim_schema_version']==2,'original_schema2_claim')
    observed=first['original_coordinator'];kernel=observed['current_kernel_identity']
    need(observed['kind']=='axone_current_owned_coordinator_observation' and observed['schema_version']==1 and
        observed['identity']==identity and kernel['creation_filetime']==identity['creation_filetime'] and
        os.path.samefile(kernel['executable'],identity['executable']) and observed['actual_named_Job_membership'] is True,
        'claim_original_kernel_identity_and_named_Job_membership')
    limits=observed['kernel_limits'];expected=POLICY['owner_limits']
    need(limits['flags']==8712 and limits['memory_bytes']==expected['memory_bytes'] and
        limits['maximum_processes']==expected['maximum_processes'] and
        0<=limits['peak_job_memory_bytes']<=expected['memory_bytes'],'claim_original_kernel_limits')
    need(observed['request']==ref(PRIMARY/'owned-job/request.json') and
        observed['identity_record']==ref(PRIMARY/'owned-job/owned-process.json') and
        first['original_gate_specification']==ref(PRIMARY/'gate-specification.json') and
        observed['process_created_or_stopped_by_this_function'] is observed['models_executed_by_this_function'] is False,
        'claim_bound_original_request_identity_and_gate')


def qualify_helpers():
    """Use accepted closed584 metadata; do not execute or copy that model."""
    directory=C/'p8-peer584-minipc-01'
    subjects=[(directory/'owned-job',dict(pid=5648,creation_filetime='134414569776141774',
        job='Local\\AxoneWorker-5a947d4c-a4fe-4b2b-abe7-aeeb4c7b49c5'),dict(memory_bytes=4*GIB,maximum_processes=16,maximum_wall_seconds=5400)),
        (directory/'native-gate/process',dict(pid=3920,creation_filetime='134414569909131519',
        job='Local\\TimeLearner-037a572a-4441-4403-a6ef-fb0e9486a7cf'),dict(memory_bytes=2*GIB,maximum_processes=8,maximum_wall_seconds=3600))]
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
        else:raise ValueError('p8_peer_publication_changed_actor_metadata_accepted_'+label)
    need(len(accepted)+len(faults)==5,'five_real_metadata_checks')
    first=read(PRIMARY/'first-native-claim.json');identity=read(PRIMARY/'owned-job/owned-process.json')
    need(identity['pid']==POLICY['expected_owner']['pid'] and
        identity['creation_filetime']==POLICY['expected_owner']['creation_filetime'] and
        identity['job_name']==POLICY['expected_owner']['job'],'actual_original_owner_for_claim_controls')
    audit_first_claim(first,identity);claim_faults=[]
    for label in ('pid','creation','membership','gate_bytes'):
        changed=copy.deepcopy(first)
        if label=='pid':changed['original_coordinator']['identity']['pid']+=1
        elif label=='creation':changed['original_coordinator']['current_kernel_identity']['creation_filetime']=str(int(identity['creation_filetime'])+1)
        elif label=='membership':changed['original_coordinator']['actual_named_Job_membership']=False
        else:changed['original_gate_specification']['sha256']='0'*64
        try:audit_first_claim(changed,identity)
        except ValueError as error:claim_faults.append(dict(field=label,rejected=True,reason=str(error)))
        else:raise ValueError('p8_peer_publication_changed_original_claim_accepted_'+label)
    marker_controls=[]
    count=len(accepted)+len(faults)+1+len(claim_faults)+len(marker_controls)
    need(count==POLICY['closed_control_helper_checks'],'all_declared_real_metadata_checks')
    result=dict(complete=True,positive_actors=accepted,negative_controls=faults,
        original_first_claim=ref(PRIMARY/'first-native-claim.json'),positive_claim_checks=1,negative_claim_controls=claim_faults,
        actual_checks=count,models_executed=False,Native_replayed=False)
    if marker_controls:result['closed_controller_and_existing_context_controls']=marker_controls
    save(ctx.out/'closed-control-helper-checks.json',result)


def evidence(parent,own,root):
    admission,condition,case_path,receiver,claim=parent.basis(root,own,claim_absent=False)
    owner=transport.closed_actor(PRIMARY/'owned-job',POLICY['expected_owner'],POLICY['owner_limits'])
    need(owner['result']==read(PRIMARY/'owner.json'),'same_whole_closed_owner_receipt')
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
    entry=C/POLICY['parent_entry'];request=owner['request']
    need(request['arguments']==['--worker'] and request['entry']==file_record(entry),'actual_declared_owner_entry')
    manifest=read(PRIMARY/'runtime.json');verify_runtime(manifest);closure=source_closure(SDK)
    need(closure==manifest['source_closure'] and len(closure)==8 and closure['root']['head']==support.SDK_ROOT and
        runtime_content_identity(manifest)==manifest['runtime_identity'] and digest_json(manifest['runtime_identity'])==FP and
        manifest['runtime_fingerprint']==FP,'exact_unchanged_scientific_runtime_and_clean_SDK')
    result=read(PRIMARY/'result.json')
    need(result['kind']==POLICY.get('execution_result_kind','axone_windows_peer_p8_traincal_native_gate') and result['schema_version']==1 and
        result['case_id']==CASE and result['attempt_id']==ATTEMPT and result['execution_node']==ctx.node and
        result['selected_test_id']==ID and result['producer_root']==SOURCE and result['producer_bin']==BIN and
        result['execution_scope']==POLICY['execution_scope'] and
        result['finished'] is True and (result['complete'] is True or bool(result.get('error'))),'declared_terminal_case_outcome')
    need(result['independent_Test_executed'] is result['Train25_reexecuted'] is result['compiler_executed'] is
        result['scientific_reading_complete'] is result['full_P8_accepted'] is False,'no_unearned_scientific_scope')
    issues=[];native=None;known=[];other=[];gate=None;module_bytes_checked=False
    try:
        specification=read(PRIMARY/'gate-specification.json');first=read(PRIMARY/'first-native-claim.json')
        audit_first_claim(first,owner['identity'])
        need(record(claim)==record(PRIMARY/'first-native-claim.json') and first['producer_root']==SOURCE and first['producer_bin']==BIN and
            first['case_id']==CASE and first['attempt_id']==ATTEMPT and first['physical_execution_sha256']==PHYSICAL and
            first['runtime_fingerprint']==FP and first['capacity_admission']==admission['current_capacity_admission'] and
            first['data_inputs']==specification['data_inputs'] and len(first['data_inputs'])==2 and
            first['automatic_native_retry_allowed'] is first['independent_Test_available_to_training'] is False,'one_original_claim_and_real_quantity')
        need(specification['schema_version']==8 and specification['expected_test_ids']==[ID] and
            specification['maximum_wall_seconds']==POLICY['native_limits']['maximum_wall_seconds'] and
            specification['cooperative_runtime_capture'] is True and specification['artifact_directories']=={} and
            specification['process_limits']=={k:POLICY['native_limits'][k] for k in ('memory_bytes','maximum_processes')},
            'exact_two_input_scientific_gate')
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
            guard['limits']['maximum_wall_seconds']==POLICY['native_limits']['maximum_wall_seconds'] and
            guard['wall_ownership']['actual_Native_wall_seconds']==POLICY['native_limits']['maximum_wall_seconds'] and
            guard['wall_ownership']['legacy_constructor_wall_projection']==86400 and
            preflight['central15_Native_lock_acquired'] is False,'actual_declared_guard_and_host_admission')
        audit_memory_placement(parent,manifest,first,admission,guard,preflight)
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
        original_first_claim=ref(claim) if claim.is_file() else None,capacity_admission=admission['current_capacity_admission'],
        independent_TrainCal_reading_complete=False,scientific_verdict=None)


def audit_memory_placement(parent,manifest,first,admission,guard,preflight):
    checks_path=PRIMARY/'memory-adapter-checks.json';checks=read(checks_path)
    need(record(checks_path)==POLICY['expected_memory_checks'] and checks['complete'] is True and
        checks['checks']==3 and checks['own_fixture_cancel_files_only'] is True and
        checks['Native_executed'] is checks['processes_terminated'] is False,'actual_three_preclaim_memory_controls')
    memory=guard['cohost_memory_guard'];lane=memory['lane']
    need(preflight['own_peer_host_slots_held'] is True and preflight['central15_Native_lock_acquired'] is False and
        memory['only_own_cancel_file_written'] is True and memory['process_termination_performed_by_this_guard'] is False and
        memory['actual_OS_provider'] is False and lane['name']=='MINIPC_P8_primary_v1' and
        lane['minimum_available_before_start_bytes']==12*GIB and lane['minimum_available_during_run_bytes']==2*GIB and
        memory['samples']>=1 and memory['minimum_observed_available_bytes']>=2*GIB and
        checks['actual_runtime_provider']=='Win32_GlobalMemoryStatusEx_MINIPC_resources' and
        checks['default_server15_provider_used'] is False,'qualified_custom_actual_MINIPC_provider_not_server15_default')
    root=parent.shared_root()
    placement=parent.shared_ref(root,read(root/'Reviews/p8-minipc-span480-placement588-01/verification.json')['placement'])
    need(first['central588_placement']==ref(placement) and first['exact_Git_placement']==parent.POLICY['actual_placement'] and
        first['central582_admission']==admission['previous_admission'] and
        admission['execution_node']=='MINIPC' and admission['previous_execution_node']=='RYZEN7-5825U' and
        parent.qualified_fixture()==manifest['compiled_fixture_context'],'explicit_placement_and_unchanged_actual_fixture')


def qualify_closed_controller(parent_source,parent_own):
    original=read(PRIMARY/'closed-controller.json');audit_controller(PRIMARY,SOURCE,BIN,original)
    results=[dict(control='actual_closed_parent_controller',accepted=True,marker=ref(PRIMARY/'closed-controller.json'))]
    for label in ('source_root','owner_exit','case_digest'):
        changed=copy.deepcopy(original)
        if label=='source_root':changed['producer_root']='0'*40
        elif label=='owner_exit':changed['actual_closed_owner']['process_times']['exit_filetime']='1'
        else:changed['case_result']['sha256']='0'*64
        try:audit_controller(PRIMARY,SOURCE,BIN,changed)
        except ValueError as error:results.append(dict(control=label,rejected=True,reason=str(error)))
        else:raise ValueError('p8_minipc_publication_changed_closed_controller_accepted_'+label)
    existing_context(PRIMARY/'execution-context',parent_source,parent_own)
    results.append(dict(control='actual_closed_parent_all_source_bytes',accepted=True))
    need(len(results)==POLICY['closed_controller_helper_checks']==5,'five_real_closed_controller_controls')
    save(ctx.out/'closed-controller-helper-checks.json',dict(complete=True,actual_checks=5,results=results,
        Native_executed=False,models_executed=False,processes_created_or_stopped=False))


def audit_controller(primary,source,bin_commit,value):
    need(value['complete'] is True and value['producer_root']==source and value['producer_bin']==bin_commit and
        value['actual_closed_owner']==read(primary/'owner.json')==read(primary/'owned-job/result.json') and
        value['actual_closed_owner']['all_processes_closed'] is True and value['case_result']==ref(primary/'result.json') and
        value['case_complete']==read(primary/'result.json')['complete'] and value['Native_replayed'] is
        value['scientific_reading_complete'] is False,'actual_final_closed_parent_controller')


def wait_closed_controller():
    """The owner receipt precedes568's final context copy; wait for its marker."""
    deadline=time.monotonic()+POLICY['closed_controller_maximum_wait_seconds'];path=PRIMARY/'closed-controller.json'
    while True:
        value=None
        if path.is_file():
            try:value=read(path)
            except (OSError,ValueError):pass
        if value is not None:
            audit_controller(PRIMARY,SOURCE,BIN,value)
            return ref(path)
        need(time.monotonic()<deadline,'parent_controller_marker_missing_without_retry_authority');time.sleep(.25)


def existing_context(directory,parent_source,parent_own):
    """Verify already copied execution evidence, without adding files to it."""
    need(read(directory/'source.json')==parent_source,'same_closed_parent_source_descriptor')
    for row in parent_source['files']:
        need(Path(row['name']).name==row['name'] and record(directory/row['name'])==
            {k:row[k] for k in ('bytes','sha256')}==record(parent_own/row['name']),'every_closed_parent_source_byte')
    for name in ('source.json','protocol.json','source-packet-verification.json'):
        need(record(directory/name)==record(parent_own/name),'every_closed_parent_context_byte')


def worker():
    state=dict(complete=False,finished=False,Native_executed=False,models_executed=False,compiler_executed=False,
        new_claims_created=False,new_reservations_created=False,scientific_reading_attested=False,full_P8_accepted=False)
    try:
        own,p=ctx.declaration();qualify_helpers()
        parent_own=C/POLICY['parent_source_directory'];path=parent_own/POLICY['parent_entry']
        need(path.read_bytes()==ctx.blob(parent_own/'git-receiver',SOURCE,
            POLICY['parent_workspace_entry']) and
            path.read_bytes()==(C/path.name).read_bytes(),'actual_original_parent_entry')
        parent=load('P8_publication_actual_parent',path);parent.ctx.out=ctx.out/'parent-source-reading';parent.ctx.out.mkdir(exist_ok=False)
        parent_source,_=parent.ctx.declaration();need(parent_source['root_commit']==SOURCE and parent_source['bin_commit']==BIN,'original_source_pair')
        observed=transport.wait_owner(PRIMARY,p['expected_owner'],p['maximum_wait_seconds']);save(ctx.out/'actual-owner-wait.json',observed)
        if p.get('closed_parent_controller_required',False):
            marker=wait_closed_controller();existing_context(PRIMARY/'execution-context',parent_source,parent_own)
            qualify_closed_controller(parent_source,parent_own)
            save(ctx.out/'actual-closed-controller.json',dict(complete=True,marker=marker,models_executed=False))
        root=parent.shared_root();checked=evidence(parent,parent_source,root);save(ctx.out/'closed-peer-evidence.json',checked)
        rows,total=transport.inventory(PRIMARY,p['maximum_primary_bytes'],p['maximum_files']);target=root/p['central_attempt_relative']
        need(not target.exists() and shutil.disk_usage(root).free>=8*GIB,'fresh_central_attempt_and_space')
        target.mkdir(exist_ok=False)
        for name,value in rows.items():transport.copy_new(PRIMARY/name,target/name,value)
        context=target/'execution-context'
        if p.get('closed_parent_controller_required',False):existing_context(context,parent_source,parent_own)
        else:
            context.mkdir(exist_ok=False)
            for row in parent_source['files']:
                transport.copy_new(parent_own/row['name'],context/row['name'],{k:row[k] for k in ('bytes','sha256')})
            for name in ('source.json','protocol.json','source-packet-verification.json'):
                transport.copy_new(parent_own/name,context/name,record(parent_own/name))
        need(transport.inventory(PRIMARY,p['maximum_primary_bytes'],p['maximum_files'])==(rows,total),'entire_original_attempt_unchanged_after_copy')
        save(target/POLICY['transport_name'],dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],execution_node=ctx.node,
            origin=str(PRIMARY),authoritative_destination=str(D/p['central_attempt_relative']),files=rows,total_origin_bytes=total,evidence=checked,
            original_parent_source=parent_source,positive_and_closed_negative_outcomes_retained=True,
            Native_replayed=False,new_claims_created=False,new_reservations_created=False,scientific_reading_attested=False,full_P8_accepted=False))
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],central_attempt_relative=p['central_attempt_relative'],
            transport=ref(target/POLICY['transport_name']),origin_files=len(rows),origin_bytes=total,
            positive_closed_Native_evidence_complete=checked['positive_closed_Native_evidence_complete'],
            central_seal_quantity_and_independent_TrainCal_reading_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(ctx.out/'verification.json',state);return 0 if state['complete'] else 1


def publish_closed_controller():
    value=read(ctx.out/'verification.json');owner=read(ctx.out/'owner.json')
    need(value['complete'] is True and natural(owner) and owner==read(ctx.job/'result.json'),'closed_publication_worker')
    parent_root=load('P8_publication_root_lookup',C/POLICY['parent_source_directory']/POLICY['parent_entry'])
    parent_root.ctx.out=ctx.out # Only error receipts would be written here.
    root=parent_root.shared_root();target=root/value['central_attempt_relative']/POLICY['publication_directory'];target.mkdir(exist_ok=False)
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


