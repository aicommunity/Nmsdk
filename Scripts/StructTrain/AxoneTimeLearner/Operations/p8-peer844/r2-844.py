"""Read both actual681 closed publications with the verified 646 context with three explicitly revised modules."""
from contextlib import redirect_stdout
import importlib.util
import io
from pathlib import Path
import sys
import time
import traceback
from types import SimpleNamespace
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer844-source-01';SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
spec=importlib.util.spec_from_file_location('reader844_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json');GIB=1024**3
support.need(P['kind']=='axone_P8_full_rewired_R2_reader844' and P['node']=='AQUA3060' and
    P['Native_allowed'] is P['new_claims_allowed'] is P['new_reservations_allowed'] is False and P['maximum_wait_seconds']==60 and
    P['limits']==dict(memory_bytes=4*GIB,maximum_processes=16,maximum_wall_seconds=7200),'finite844_full_data_reader')
ctx=support.PeerControl(844,Path(__file__),P,source_files=14)
OUT=D/'Reviews/p8-rewired-R2-844-reading-01';PUB=C/'p8-peer683-aqua3060-01'
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/'
ARCHIVE_ID='7d37d9df-beda-4bdd-9cc2-7068e364f154'


def read_one(expected,publication,sealer,contract,sequential,interleaved,transport):
    label=expected['label'];output=OUT/label;output.mkdir()
    result=dict(workflow_complete=False,closed_case_accounted=False,data_semantics_complete=False,Native_executed=False,
                independent_Test_performed=False,native_cold_import_performed=False,full_P8_accepted=False)
    try:
        primary=D/'NativeChecks'/expected['attempt_id'];pointer=D/'Seals'/expected['attempt_id']/'pointer.archive.json'
        support.need(publication['complete'] is True and Path(publication['archive'])==primary and publication['attempt_id']==expected['attempt_id'] and
            publication['case_id']==expected['case_id'] and publication['Native_replayed'] is False,'exact_actual683_case_publication')
        support.need(support.record(pointer)=={k:publication['archive_pointer'][k] for k in ('bytes','sha256')},'same_published_pointer')
        arguments=dict(data_root=D,archive_id=ARCHIVE_ID,maximum_bytes=8*GIB,maximum_files=50000)
        with redirect_stdout(io.StringIO()):sealer.verify(SimpleNamespace(**arguments,verify_pointer=pointer))
        status=contract.terminal(primary)
        support.need(status==publication['status'] and publication['quantity_settlement']['exceeded_reservation'] is
            publication['quantity_settlement']['over_capacity'] is False,'verified_closed_status_and_quantity')
        result.update(closed_case_accounted=True,eligible=status['full_numeric_TrainCal_reading_eligible'],archive_pointer=support.ref(pointer),status=status)
        if not status['full_numeric_TrainCal_reading_eligible']:
            result.update(workflow_complete=True,closed_negative_without_full_numeric_acceptance=True,
                original_case_result=support.ref(primary/'result.json'),original_native_result=support.ref(primary/'native-gate/process/result.json'))
        else:
            configuration=transport.read(primary/'inputs/runtime-case.json')
            support.need(transport.record(primary/'inputs/runtime-case.json')=={k:expected['admission']['runtime_case'][k] for k in ('bytes','sha256')},'original_Git_config_used_by_native')
            module=interleaved if configuration['schedule']=='safe_step_round_robin' else sequential
            support.need(configuration['schedule'] in ('safe_step_round_robin','complete_sessions') and configuration['training_binding']['method']=='managed','declared_managed_schedule')
            root=primary/'native-gate/native/P8ScientificTrainCal'
            original_store=str(Path(expected['origin_primary'])/'native-gate/native/P8ScientificCalStore')
            readout=module.read_parent(root,configuration,output,original_store_root=original_store)
            support.need(readout['complete'] is readout['whole_TrainCal_data_semantics_read'] is True and
                readout['independent_Test_performed'] is readout['native_cold_import_performed'] is readout['full_P8_accepted'] is False,'whole_TrainCal_only_not_independent_Test')
            transport.save(output/'full-reading.json',readout,maximum=8*1024**2)
            result.update(workflow_complete=True,data_semantics_complete=True,full_reading=support.ref(output/'full-reading.json'))
        with redirect_stdout(io.StringIO()):sealer.verify(SimpleNamespace(**arguments,verify_pointer=pointer))
        support.need(sum(p.stat().st_size for p in output.rglob('*') if p.is_file())<=8*GIB,'bounded_derived_reader_data')
    except Exception:result['error']=traceback.format_exc()
    transport.save(output/'reading-status.json',result)
    return result


def worker():
    value=dict(complete=False,Native_executed=False,new_claims_created=False,new_reservations_created=False,
               full_TrainCal_data_semantics_complete=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK));sys.path.insert(0,str(OWN))
        for name in ('source.json','protocol.json'):
            path=C/'p8-peer683-source-01'/name
            support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+'p8-publisher683-startup/'+name),'exact_actual683_publisher_source_context')
        source=support.read(C/'p8-peer683-source-01/source.json')
        support.need(source['root_commit']=='9d861c838ce04cfbaa21c1ed0b7b0081bb633545' and len(source['files'])==8,'actual683_publisher_identity')
        controls=support.read(PUB/'controls.json')
        support.need((PUB/'controls.json').read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+'p8-publisher683-startup/controls.json') and
            controls['complete'] is True and len(controls['faults_rejected'])==12,'qualified_actual_archive_scope_controls')
        for row in source['files']:
            support.need(support.record(C/'p8-peer683-source-01'/row['name'])=={k:row[k] for k in ('bytes','sha256')},'unchanged_actual_publisher_source')
        contract=support.load('reader844_contract',OWN/'p8_rewired_case_archive.py');node=contract.bindings(C/'p8-peer682-aqua3060-01/bindings.json')
        sealer=support.load('reader844_sealer',OWN/'Seal-Server15Attempt.py')
        actors=support.load('reader844_actors',OWN/'p8_server15_cohost_resources.py')
        transport=support.load('reader844_transport',OWN/'p8_peer_closed_transport.py')
        context=C/'p8-reader646-context-frozen-01';inventory_path=context/'module-inventory.json'
        support.need(inventory_path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
            'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/interleaved-reader-context-v1/context646.json'),'exact_Git_frozen646_inventory')
        for name in ('verification.json','owner.json'):
            path=C/'p8-peer646-aqua3060-01'/name
            support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+'p8-context646/'+name),'actual_closed646_qualification')
        qualification=support.read(C/'p8-peer646-aqua3060-01/verification.json')
        support.need(qualification['complete'] is True and qualification['tests_run']==55 and support.natural(support.read(C/'p8-peer646-aqua3060-01/owner.json')),'qualified_full25_module_context')
        records=support.read(inventory_path)['records']
        loader=support.load('reader844_loader',OWN/'p8_interleaved_reader_context.py')
        prior=C/'p8-peer684-aqua3060-01'
        support.need(support.record(prior/'verification.json')['sha256']==P['failed_reading'] and
            support.read(prior/'owner.json')['all_processes_closed'] and support.natural(support.read(PUB/'owner.json')),
            'prior_reader_and_publisher_closed')
        failed=support.read(prior/'verification.json')
        support.need(len(failed['cases'])==2 and all(r['eligible'] and not r['workflow_complete'] and
            r['error'].strip().endswith('p8_scientific_parent_fixed_receiving_bank_and_receiver_physics')
            for r in failed['cases'].values()),'both_prior_static_identity_failures')
        value['prior_failure']=failed
        revised=OUT/'context844'
        revised.mkdir()
        sources={}
        for name,rec in records.items():
            src=context/'modules'/name
            support.need(support.record(src)==rec and Path(name).name==name,'immutable646')
            if name in ('p8_scientific_parent_reading.py','p8_interleaved_managed_journal.py','p8_interleaved_parent_reading.py'):src=OWN/name
            (revised/name).write_bytes(src.read_bytes())
            sources[name]=support.record(revised/name)
        support.need(sum(records[k]!=sources[k] for k in records)==3,'three_reader_changes')
        interleaved=loader.load_reader_context(revised,sources)
        sequential=sys.modules['p8_scientific_parent_reading']
        value['updated_modules']={k:r for k,r in sources.items() if records[k]!=r}
        done={}
        previous=C/'p8-peer843-aqua3060-01'
        proof=support.read(previous/'verification.json')
        support.need(support.record(previous/'verification.json')['sha256']==P['prior843'] and
            support.read(previous/'owner.json')['all_processes_closed'] and not proof['complete'] and
            proof['cases']['roundrobin']['error'].strip().endswith('p8_scientific_parent_exact_verdict_from_measured_residuals'),
            'preserved_843_failure')
        seq=proof['cases']['seq']
        support.need(seq['workflow_complete'] and seq['data_semantics_complete'] and
                     support.ref(seq['full_reading']['path'])==seq['full_reading'],'retained_843_sequential')
        done['seq']=seq
        value['previous_sequential_reading_reused']=True
        import copy
        for expected in node['cases']:
            label=expected['label']
            primary=D/'NativeChecks'/expected['attempt_id']
            pointer=D/'Seals'/primary.name/'pointer.archive.json'
            support.need(support.record(pointer)['sha256']==P['pins'][label] and
                support.ref(pointer)==failed['cases'][label]['archive_pointer'],'pinned_archive')
            arguments=dict(data_root=D,archive_id=ARCHIVE_ID,maximum_bytes=8*GIB,maximum_files=50000)
            with redirect_stdout(io.StringIO()):sealer.verify(SimpleNamespace(**arguments,verify_pointer=pointer))
            if label=='seq':continue
            study=sequential.Study(primary/'native-gate/native/P8ScientificTrainCal')
            image=study.json('train14.json')['receiver_model_identity']
            reference=study.json('joint0.json')['receivers'][1]['model_before']
            support.need(sequential.r2_arbor_identity(image,reference['sha256'])==reference,'joint_equivalent')
            rejected=[]
            for fault in ('port','bank','physics','hash'):
                bad=copy.deepcopy(image)
                if fault=='port':bad['model']['stimulus_ports'][0]['id']='axon_R02_p2'
                if fault=='bank':bad['model']['bindings'][0]['target']='$.Dendrite2_1.ExcSynapse1:Input'
                if fault=='physics':bad['model']['nodes'][0]['parameters']['NumSomaMembraneParts']['data']['value']='3'
                bad['sha256']='0'*64 if fault=='hash' else sequential.digest(bad['model'])
                try:sequential.r2_arbor_identity(bad,reference['sha256'])
                except ValueError:rejected.append(fault)
                else:raise ValueError('accepted_'+fault)
            path=PUB/label/'publication.json'
            done[label]=read_one(expected,transport.read(path),sealer,contract,sequential,interleaved,transport)
            done[label]['negative_controls']=rejected
        support.need(all(support.record(context/'modules'/n)==r for n,r in records.items()) and
                     all(support.record(revised/n)==r for n,r in sources.items()),'immutable_contexts')
        ctx.declaration()
        value.update(complete=all(r['workflow_complete'] for r in done.values()),producer_root=own['root_commit'],cases=done,
            full_TrainCal_data_semantics_complete=all(r['data_semantics_complete'] for r in done.values()),
            scientific_TrainCal_cases_read=sum(r['data_semantics_complete'] for r in done.values()),independent_Test_performed=False,
            native_cold_import_performed=False,scientific_condition_success_not_required_for_completion=True)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    if OUT.is_dir():transport.save(OUT/'verification.json',value) if 'transport' in locals() else support.save(OUT/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())