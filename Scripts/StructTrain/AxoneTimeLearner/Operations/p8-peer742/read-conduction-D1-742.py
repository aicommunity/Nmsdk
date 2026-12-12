"""Wait for actual740; archive/account once and read all passive D1 samples."""
import copy
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer742-source-01';SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_peer_closed_transport as transport
P=support.read(OWN/'protocol.json');GIB,MIB=1024**3,1024**2
support.need(P['kind']=='axone_P8_conduction742_closed_D1_reader' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','compiler_allowed','new_claims_allowed','new_reservations_allowed')) and
    P['maximum_wait_seconds']==5400 and P['limits']==dict(memory_bytes=4*GIB,maximum_processes=16,maximum_wall_seconds=14400),
    'finite742_existing_D1_only')
ctx=support.PeerControl(742,Path(__file__),P,source_files=12)
OUT=D/'Reviews/p8-conduction742-full-reading-01';PRIMARY=D/'Reviews/p8-conduction740-first-reference-01'
DIRECTORY=C/'p8-peer740-aqua3060-01';ATTEMPT='p8-conduction740-n15-span50-r01-hetero-teacher-plastic-d1-01'
ARCHIVE=D/'NativeChecks'/ATTEMPT
CONFIG='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/conduction-diagnostics-v1/D1-span50-r01-hetero-teacher-plastic-inputs.json'
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-conduction740-startup/'
ARCHIVE_ID='7d37d9df-beda-4bdd-9cc2-7068e364f154'


def copy_exact(source,target):
    source,target=Path(source),Path(target);row=support.record(source)
    transport.copy_new(source,target,row);return row


def retain(own,config,source):
    wait=transport.wait_owner(DIRECTORY,dict(pid=7748,creation_filetime='134415289060772133',
        job=r'Local\AxoneWorker-6eaa81a7-0e37-41b2-ab5a-0ca038da3da5'),P['maximum_wait_seconds'])
    support.save(OUT/'wait-result.json',wait)
    proof=support.read(DIRECTORY/'verification.json');owner=support.read(DIRECTORY/'owner.json')
    support.need(owner==support.read(DIRECTORY/'owned-job/result.json') and owner['all_processes_closed'] is True and
        proof==support.read(PRIMARY/'verification.json'),'same_original740_closed_result')
    # Preserve the whole closed attempt even if its later scientific audit fails.
    inventory,total=transport.inventory(PRIMARY,512*MIB,10000)
    support.need(not ARCHIVE.exists(),'fresh_archive_never_new_model_execution');ARCHIVE.mkdir()
    for name,row in inventory.items():transport.copy_new(PRIMARY/name,ARCHIVE/name,row)
    controller=transport.inventory(DIRECTORY/'owned-job',16*MIB,128)[0]
    for name,row in controller.items():transport.copy_new(DIRECTORY/'owned-job'/name,ARCHIVE/'controller'/name,row)
    context=ARCHIVE/'execution-context';context.mkdir()
    for name in [row['name'] for row in source['files']]+['source.json','protocol.json','source-packet-verification.json']:
        copy_exact(C/'p8-peer740-source-01'/name,context/name)
    raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],CONFIG)
    with (context/'configuration.json').open('xb') as stream:stream.write(raw)
    manifest=support.read(config['runtime_manifest']['path']);copy_exact(config['runtime_manifest']['path'],context/'runtime.json')
    for row in [manifest['executable'],manifest['app_ini'],*manifest['resolved_libraries'],*manifest['runtime_auxiliary_files'].values()]:
        copy_exact(row['path'],ARCHIVE/'runtime'/Path(row['path']).name)
    support.save(OUT/'original-primary-inventory.json',inventory)
    support.save(ARCHIVE/'result.json',dict(kind='axone_P8_passive_conduction_D1_case',schema_version=1,
        execution_node='AQUA3060',attempt_id=ATTEMPT,origin=str(PRIMARY),archival_producer_root=own['root_commit'],
        original_producer_root=source['root_commit'],original_primary_inventory=support.ref(OUT/'original-primary-inventory.json'),
        numerical_equivalence_attested=False,full_training_executed=False,causal_localization_attested=False))
    support.need(support.natural(owner) and proof['complete'] is True,'original740_closed_success_required_for_positive_archive')
    support.need(all(support.record(PRIMARY/name)==row for name,row in inventory.items()),'closed_primary_unchanged_after_copy')
    return inventory


def archive_and_account(own):
    contract=support.load('D1_742_archive',OWN/'p8_conduction_diagnostic_archive.py')
    status=contract.terminal(ARCHIVE);controls=[];original_read=contract.read
    faults=[('fake_full_training','verification.json',lambda d:d.update(full_training_executed=True)),
        ('wrong_origin','result.json',lambda d:d.update(origin='E:/wrong')),
        ('wrong_native_identity','native-gate/process/owned-process.json',lambda d:d.update(creation_filetime='0')),
        ('wrong_native_budget','native-gate/process/request.json',lambda d:d.update(memory_bytes=4*GIB)),
        ('wrong_claim','first-native-claim.json',lambda d:d.update(physical_execution_sha256='0'*64)),
        ('wrong_source','execution-context/source.json',lambda d:d.update(root_commit='0'*40)),
        ('wrong_node','result.json',lambda d:d.update(execution_node='MINIPC')),
        ('fake_learning','native-gate/native/P8ConductionPassiveDiagnostic/study.json',lambda d:d.update(local_plasticity_presentations=1)),
        ('old_claim_reuse','first-native-claim.json',lambda d:d.update(original_scientific_claim_reused=True))]
    for name,relative,change in faults:
        def faulty(path,relative=relative,change=change):
            document=original_read(path)
            if Path(path)==ARCHIVE/relative:change(document)
            return document
        contract.read=faulty
        try:
            try:contract.terminal(ARCHIVE)
            except ValueError:controls.append(name)
            else:raise RuntimeError('D1 archive fault accepted: '+name)
        finally:contract.read=original_read
    support.need(len(controls)==9,'all_nine_actual_archive_faults_rejected')
    support.save(OUT/'archive-controls.json',dict(complete=True,controls=controls,actual_archive_modified=False))
    sealer=support.load('D1_742_sealer',OWN/'Seal-Server15Attempt.py')
    support.need(sealer.terminal(ARCHIVE,'native')==status,'actual_new_sealer_dispatch_matches_contract')
    args=dict(data_root=D,archive_id=ARCHIVE_ID,maximum_bytes=GIB,maximum_files=10000)
    pointer_path=D/'Seals'/ATTEMPT/'pointer.archive.json'
    with redirect_stdout(io.StringIO()):
        sealer.seal(SimpleNamespace(**args,attempt=ARCHIVE,role='native',seal_id=ATTEMPT))
        sealer.verify(SimpleNamespace(**args,verify_pointer=pointer_path))
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    pool=DiskCapacity(C/'bound-runtime-control-primary-capacity-v1')
    ticket=support.read(PRIMARY/'first-native-claim.json')['capacity_admission']['ticket']
    pointer=support.read(pointer_path);settlement=pool.commit_closed(ticket['token'],pointer['total_bytes'],pointer)
    support.need(settlement['exceeded_reservation'] is settlement['over_capacity'] is False,'same_original741_ticket_inside_reservation')
    support.save(OUT/'quantity-settlement.json',dict(complete=True,pointer=support.ref(pointer_path),settlement=settlement,
        new_reservations_created=False))
    return sealer,args,pointer_path,status


def scientific_reading(config,sealer,args,pointer_path):
    # The immutable simulator SDK predates these scientific readers. Install
    # the exact full closure that already read the original630/731 window.
    import p8_cohort_independent_reading as loader
    context=C/'p8-reader607-context-frozen-01'
    proof=support.read(context/'verification.json');owner=support.read(context/'owner.json')
    support.need(support.record(context/'verification.json')==P['context_proof'] and
        support.record(context/'owner.json')==P['context_owner'] and proof['complete'] is True and
        proof['source_files']==19 and support.natural(owner),'qualified_full19_module_context607')
    loader.load_reader_context(context/'modules',proof['records'])
    from p8_scientific_artifact_reading import Study
    from p8_scientific_dense_reading import read_window,same_events
    import p8_conduction_passive_reading as passive
    original=D/'NativeChecks/p8-local596-n8-span50-r01-hetero-teacher-plastic-01'
    oldpointer=Path(config['original_archive_pointer']['path'])
    support.need(support.ref(oldpointer)==config['original_archive_pointer'] and
        oldpointer.read_bytes()==ctx.blob(ctx.receiver/'Bin',support.read(OWN/'source.json')['bin_commit'],
            'Docs/StructTrain/AxoneTimeLearner/Attempts/p8-teacher50-closed630/plastic/pointer.archive.json'),
        'same_original_sealed_baseline')
    oldargs=dict(data_root=D,archive_id=ARCHIVE_ID,maximum_bytes=8*GIB,maximum_files=50000)
    with redirect_stdout(io.StringIO()):sealer.verify(SimpleNamespace(**oldargs,verify_pointer=oldpointer))
    baseline=Study(original/'native-gate/native/P8ScientificTrainCal')
    current=Study(ARCHIVE/'native-gate/native/P8ConductionPassiveDiagnostic')
    condition=support.read(config['data_inputs'][0]['path'])
    support.need(current.json('case.json')==baseline.json('case.json')==condition,'exact_original_case_in_both_studies')
    support.need(current.json('diagnostic-control.json')==support.read(config['data_inputs'][2]['path']),
        'same_explicit_D1_control_inside_actual_study')
    window=baseline.json('train0.json');observed=current.json('train0.json')
    support.need(window['purpose']==observed['purpose']=='CapturingReferences' and
        window['input_index']==observed['input_index']==0 and window['receiver_id']==observed['receiver_id']=='R01',
        'same_first_reference_presentation')
    ticks=condition['training_binding']['receiver_targets'][0]['original_row']['expected_source_ticks']
    old_read=read_window(baseline.root,window['traces'],['R01'],ticks)
    new_read=read_window(current.root,observed['traces'],['R01'],ticks)
    same_events(old_read['source_events'],window['source_events']);same_events(new_read['source_events'],observed['source_events'])
    for checked,entry in ((old_read,window),(new_read,observed)):
        support.need(1<=len(entry['terminal_events'])<=4,'original_probe_serialized_terminal_prefix')
        for actual,saved in zip(checked['receivers'][0]['terminal_events'],entry['terminal_events']):same_events(actual,saved)
    header=['tick','time','source']+['R01_terminal'+str(n) for n in range(4)]+['R01_soma'+str(n) for n in range(4)]+[
        'R01_lt_input','R01_output','R01_lt_output','R01_lt_potential']
    dense=passive.compare_scalars(baseline.root,window['traces']['dense'],current.root,observed['traces']['dense'],header)
    feedback_header=['tick','time','feedback_origin','feedback0','feedback1','feedback2','feedback3']
    feedback=passive.compare_scalars(baseline.root,window['traces']['feedback'],current.root,observed['traces']['feedback'],feedback_header)
    # Use an actual frame twice, perturbing only its in-memory parsed scalar.
    # This proves one-ULP sensitivity without modifying either scientific file.
    fault=passive.compare_scalars(current.root,observed['traces']['dense'],current.root,observed['traces']['dense'],
        header,perturb_current=(0,7))
    support.need(fault['differing_scalars']==1 and fault['explicit_reader_fault_injected'] is True,'actual_one_ULP_fault_detected')
    fingerprints_equal=baseline.json('initial-fingerprints.json')==current.json('initial-fingerprints.json')
    events_equal=old_read['source_events']==new_read['source_events'] and old_read['receivers']==new_read['receivers']
    before=current.json('session-before-stop.json');after=current.json('session-after-stop.json');active=before['active_training']
    support.need(before['phase']=='Ready' and after['phase']=='Stopped' and before['receiver_count']==after['receiver_count']==1 and
        before['completed_receivers']==after['completed_receivers']==0 and after['temporary_helpers_remaining']==0 and
        after['recovery_required'] is after['sessions_complete'] is False and
        active['learning_presentations']==0 and active['edit_journal']==[] and
        after['interrupted_session']['training_before_stop']==active,'intentional_boundary_zero_local_updates_and_cleanup')
    declaration=current.json('passive-sites.json');intermediate=current.json('intermediate-trace.json')
    detail=passive.read_intermediate(current.root,intermediate,declaration,observed['traces']['dense'])
    equivalent=dense['differing_scalars']==feedback['differing_scalars']==0 and fingerprints_equal and events_equal
    support.save(OUT/'common-signal-comparison.json',dict(complete=True,dense=dense,feedback=feedback,
        initial_fingerprints_equal=fingerprints_equal,full_measured_events_and_ranges_equal=events_equal,
        actual_one_ULP_fault_detected=True,fault_control=fault,baseline_numerical_equivalence_for_one_window=equivalent,
        original_baseline_recalculated=False,model_executed_by_reader=False,causal_localization_attested=False))
    detail['interpretable_against_original_baseline']=equivalent
    transport.save(OUT/'intermediate-reading.json',detail,maximum=64*MIB)
    support.save(OUT/'study-byte-reading.json',current.remaining_bytes())
    with redirect_stdout(io.StringIO()):
        sealer.verify(SimpleNamespace(**args,verify_pointer=pointer_path))
        sealer.verify(SimpleNamespace(**oldargs,verify_pointer=oldpointer))
    support.need(all(support.record(context/'modules'/name)==row for name,row in proof['records'].items()),'all19_reader_modules_unchanged')
    return dict(baseline_numerical_equivalence_for_one_window=equivalent,dense_scalars_compared=dense['scalars'],
        feedback_scalars_compared=feedback['scalars'],intermediate_scalars_read=detail['scalars'],
        intermediate_sites_read=len(detail['sites']),count_changing_sites=detail['count_changing_sites'],
        comparison=support.ref(OUT/'common-signal-comparison.json'),intermediate_reading=support.ref(OUT/'intermediate-reading.json'),
        original_baseline_recalculated=False,all_intermediate_events_retained=True)


def worker():
    value=dict(complete=False,Native_executed=False,models_executed=False,compiler_executed=False,new_claims_created=False,
        new_reservations_created=False,quantity_settled=False,baseline_numerical_equivalence_for_one_window=False,
        causal_localization_attested=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        source_path=C/'p8-peer740-source-01/source.json'
        support.need(source_path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+'source/source.json'),
            'original740_source_descriptor')
        source=support.read(source_path)
        support.need((C/'p8-peer740-source-01/protocol.json').read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
            RAW+'source/protocol.json'),'same_original740_execution_protocol')
        support.need(source['root_commit']=='3dcd8cc0613aa16e397292505e6414c902afe50d' and
            source['bin_commit']=='b68bb78daa3c1e8e79f3b118f29a62596361862f' and len(source['files'])==5,'original_actual740_producer')
        for row in source['files']:
            support.need((C/'p8-peer740-source-01'/row['name']).read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],row['workspace_path']),
                'every_original740_source_git_blob')
        for name,path in [('controller/owned-process.json',DIRECTORY/'owned-job/owned-process.json'),
            ('native/owned-process.json',PRIMARY/'native-gate/process/owned-process.json'),
            ('first-native-claim.json',PRIMARY/'first-native-claim.json')]:
            support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+name),'same740_startup_'+name)
        raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],CONFIG);config=json.loads(raw)
        support.need(raw==(D/'Reviews/p8-conduction741-D1-admission-01/diagnostic-inputs.json').read_bytes(),
            'exact_published741_configuration')
        inventory=retain(own,config,source)
        sealer,args,pointer,status=archive_and_account(own);value['quantity_settled']=True
        value.update(scientific_reading(config,sealer,args,pointer))
        support.need(all(support.record(PRIMARY/name)==row for name,row in inventory.items()),'original740_primary_unchanged_after_reading')
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],archive_pointer=support.ref(pointer),
            archive_status=status,archive_and_original_primary_bytes_preserved=True)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    if OUT.is_dir():support.save(OUT/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
