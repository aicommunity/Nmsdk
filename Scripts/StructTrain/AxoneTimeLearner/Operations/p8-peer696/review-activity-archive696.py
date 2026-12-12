"""Read/seal/account the real695 diagnostic archive; never execute Native."""
import copy
import importlib.util
import io
import json
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer696-source-01'
PRIMARY=D/'NativeChecks/p8-activity-archive-probe695-01'
sys.path.insert(0,str(OWN))
spec=importlib.util.spec_from_file_location('archive696_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_activity_archive_probe_reader' and P['models_allowed'] is
    P['scientific_dispatch_admitted'] is P['Native_allowed'] is False,'diagnostic_reader_only')
ctx=support.PeerControl(696,Path(__file__),P,source_files=7)
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-activity695/'
BINDING='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/archive-probe-bindings-v1/probe695.json'


def worker():
    value=dict(complete=False,Native_executed=False,models_executed=False,new_reservations_created=False,
        scientific_first_claim_consumed=False,scientific_experiments_accepted=0,activity_archive_contract_qualified=False)
    try:
        own,_=ctx.declaration()
        import p8_peer_closed_transport as transport
        import p8_activity_case_archive as contract
        def raw(path):return ctx.blob(ctx.receiver/'Bin',own['bin_commit'],path)
        inventory=json.loads(raw(RAW+'raw-inventory.json'))
        support.need(len(inventory)==28,'full_original695_metadata_inventory')
        for row in inventory:
            data=raw(RAW+row['name'])
            support.need(dict(bytes=len(data),sha256=transport.hashlib.sha256(data).hexdigest())==
                {k:row[k] for k in ('bytes','sha256')},'exact_Git695_metadata')
        original=C/'p8-peer695-aqua3060-01'
        for name in ('verification.json','owner.json'):
            support.need((original/name).read_bytes()==raw(RAW+name),'same_original_closed_producer')
        proof=support.read(original/'verification.json');closed=support.read(original/'owner.json')
        support.need(proof['complete'] is proof['Native_executed'] is True and proof['models_executed'] is False and
            support.natural(closed),'actual_natural695_pure_decoder_closure')
        binding_raw=raw(BINDING)
        support.need((PRIMARY/'activity-binding.json').read_bytes()==binding_raw and
            contract.record(PRIMARY/'activity-binding.json')==P['activity_binding_record'],'exact_consumer_pinned_binding')
        binding=contract.bindings(PRIMARY/'activity-binding.json');expected=binding['cases'][0]
        observed=transport.closed_actor(original/'owned-job',contract.actor(expected['owner_identity']),contract.OWNER)
        support.need(observed['natural_success'] is True and observed['result']==closed,'real_production_sized_owner_closed')
        files,total=transport.inventory(original/'owned-job',4*1024**2,100)
        for name,record in files.items():
            target=PRIMARY/'owned-job'/name
            if target.exists():support.need(transport.record(target)==record,'same_existing_owner_bridge_byte')
            else:transport.copy_new(original/'owned-job'/name,target,record)
        if (PRIMARY/'owner.json').exists():
            support.need((PRIMARY/'owner.json').read_bytes()==(original/'owner.json').read_bytes(),'same_existing_owner_closure')
        else:transport.copy_new(original/'owner.json',PRIMARY/'owner.json',transport.record(original/'owner.json'))
        status=contract.terminal(PRIMARY)
        support.need(status['diagnostic_probe_capture_verified'] is True and status['models_executed'] is
            status['full_numeric_TrainCal_reading_eligible'] is status['full_P8_accepted'] is False,
            'full_real_closed_probe_not_scientific_evidence')
        # All fault views are isolated in this module instance. The real
        # primary and frozen source files are never changed by these controls.
        faults=[];original_read=contract.read
        def reject(label,name,edit):
            target=PRIMARY/name
            def fault_read(path,*args,**kwargs):
                data=original_read(path,*args,**kwargs)
                if Path(path)==target:
                    data=copy.deepcopy(data);edit(data)
                return data
            contract.read=fault_read
            try:
                try:contract.terminal(PRIMARY)
                except (ValueError,KeyError):faults.append(label)
                else:raise ValueError('accepted_closed_archive_fault_'+label)
            finally:contract.read=original_read
        reject('late_capture_identity','native-gate/process/capture-ack.json',lambda v:v.__setitem__('creation_filetime','0'))
        reject('runtime_identity','runtime.json',lambda v:v.__setitem__('runtime_fingerprint','0'*64))
        reject('teacher_enabled','inputs/runtime-case.json',lambda v:v['training_binding']['receiver_targets'][0].__setitem__('teacher_enabled',True))
        reject('Test_access','inputs/runtime-case.json',lambda v:v.__setitem__('independent_Test_available_to_training',True))
        reject('wrapper_result_binding','wrapper-result.json',lambda v:v['result_record'].__setitem__('sha256','0'*64))
        reject('probe_as_science','activity-binding.json',lambda v:v.__setitem__('profile','activity_TrainCal'))
        reject('source_context','activity-binding.json',lambda v:v['cases'][0]['source']['files'][0].__setitem__('sha256','0'*64))
        def corrupt_executable(rows):
            manifest=original_read(PRIMARY/'runtime.json')
            row=next(r for r in rows if r==manifest['executable']);row['sha256']='0'*64
        reject('observed_module_bytes','native-gate/process/loaded-files.json',corrupt_executable)
        support.need(len(faults)==8 and contract.terminal(PRIMARY)==status,'all_actual_data_faults_and_unchanged_status')
        sealer=support.load('activity696_sealer',OWN/'Seal-Server15Attempt.py')
        args=dict(data_root=D,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',maximum_bytes=8*1024**3,maximum_files=50000)
        pointer_path=D/'Seals'/PRIMARY.name/'pointer.archive.json'
        with redirect_stdout(io.StringIO()):
            if not pointer_path.exists():sealer.seal(SimpleNamespace(**args,attempt=PRIMARY,role='native',seal_id=PRIMARY.name))
            sealer.verify(SimpleNamespace(**args,verify_pointer=pointer_path))
        pointer=transport.read(pointer_path)
        support.need(pointer['status']==status and pointer['attempt_relative']=='NativeChecks/'+PRIMARY.name,
                     'whole_diagnostic_pointer_verified')
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        pool=DiskCapacity(C/'p8-activity695-probe-capacity-v1')
        ticket_path=Path(proof['capacity_ticket']['path']);ticket=transport.read(ticket_path)
        support.need(transport.record(ticket_path)=={k:proof['capacity_ticket'][k] for k in ('bytes','sha256')},
                     'same_original_probe_ticket')
        with pool.transaction() as db:
            allocation=db.execute('SELECT state,actual,closure_record FROM allocations WHERE token=?',(ticket['token'],)).fetchone()
            support.need(allocation is not None,'original_probe_allocation_exists');state=allocation['state']
            if state=='committed':support.need(allocation['actual']==pointer['total_bytes'] and
                json.loads(allocation['closure_record'])==pointer,'same_existing_committed_probe_pointer')
        if state=='reserved':
            pool.admit(ticket_path,case_id=ticket['case_id'],root_commit=ticket['root_commit'],
                storage_id=ticket['storage_id'],minimum_bytes=8*1024**3)
            settled=pool.commit_closed(ticket['token'],pointer['total_bytes'],pointer)
            support.need(settled['exceeded_reservation'] is settled['over_capacity'] is False,'same_ticket_quantity_settled')
        else:support.need(state=='committed','no_unknown_probe_allocation_state')
        with redirect_stdout(io.StringIO()):sealer.verify(SimpleNamespace(**args,verify_pointer=pointer_path))
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            activity_archive_contract_qualified=True,actual_diagnostic_native_capture_verified=True,
            actual_pure_decoder_Native_executed_by_predecessor=True,actual_data_faults_rejected=faults,
            pointer=transport.ref(pointer_path),status=status,total_bytes=pointer['total_bytes'],file_count=pointer['file_count'],
            original_probe_ticket_settled=True,archive_contract_source=transport.record(OWN/'p8_activity_case_archive.py'),
            qualification_scope='actual_closed_pure_decoder_controlplane_not_TrainCal_numerical_science',
            full_scientific_TrainCal_reading_still_required=True,scientific_dispatch_admitted=False)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
