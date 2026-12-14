"""Exercise generic publication/read wiring on the real closed decoder probe."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer697-source-01'
PRIMARY=D/'NativeChecks/p8-activity-archive-probe695-01'
sys.path.insert(0,str(OWN))
spec=importlib.util.spec_from_file_location('publication697_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_activity_archive_probe_reader' and P['mode']=='publication_fixture' and
    P['models_allowed'] is P['scientific_dispatch_admitted'] is P['Native_allowed'] is False,'no_model_publication_fixture')
ctx=support.PeerControl(697,Path(__file__),P,source_files=9)
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-activity696/'


def worker():
    value=dict(complete=False,Native_executed=False,models_executed=False,new_reservations_created=False,
        scientific_first_claim_consumed=False,full_scientific_TrainCal_reading_qualified=False)
    try:
        own,_=ctx.declaration()
        for name in ('verification.json','owner.json'):
            path=C/'p8-peer696-aqua3060-01'/name
            support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+name),'exact_actual696_review')
        proof=support.read(C/'p8-peer696-aqua3060-01/verification.json')
        support.need(proof['complete'] is proof['activity_archive_contract_qualified'] is True and
            proof['Native_executed'] is proof['models_executed'] is False and
            support.natural(support.read(C/'p8-peer696-aqua3060-01/owner.json')),'closed_actual_archive_controlplane_qualification')
        import p8_activity_publication as publication
        import p8_activity_case_archive as contract
        import p8_peer_closed_transport as transport
        support.need(contract.record(OWN/'p8_activity_case_archive.py')==proof['archive_contract_source'],
                     'same_qualified_archive_contract')
        before,total=transport.inventory(PRIMARY,8*1024**3,50000)
        destination=D/'Reviews/p8-activity697-copy-fixture-01'/PRIMARY.name
        copied=publication.copy_complete(PRIMARY,destination)
        support.need(contract.terminal(destination)==contract.terminal(PRIMARY),'full_copy_retains_actual_closed_provenance')
        sealer=support.load('publication697_sealer',OWN/'Seal-Server15Attempt.py')
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        pool=DiskCapacity(C/'p8-activity695-probe-capacity-v1')
        published=publication.seal_and_settle(PRIMARY,data_root=D,sealer=sealer,contract=contract,pool=pool)
        support.need(published['existing_commit_reused'] is True,'original_probe_quantity_not_reserved_or_committed_again')
        support.save(ctx.out/'publication.json',published)
        output=D/'Reviews/p8-activity697-reading-fixture-01';output.mkdir(exist_ok=False)
        reading=publication.read_published(PRIMARY,output,publication=published,data_root=D,sealer=sealer,
            contract=contract,row=None,source_raw=None,parent_reader=None)
        support.need(reading['workflow_complete'] is reading['closed_case_accounted'] is True and
            reading['data_semantics_complete'] is reading['Native_executed'] is False,
            'diagnostic_archive_never_promoted_to_TrainCal_science')
        faults=[]
        for field,bad_value in (('quantity_settled',False),('Native_replayed',True)):
            bad=copy.deepcopy(published);bad[field]=bad_value
            try:publication.read_published(PRIMARY,output,publication=bad,data_root=D,sealer=sealer,
                contract=contract,row=None,source_raw=None,parent_reader=None)
            except ValueError:faults.append(field)
            else:raise ValueError('accepted_publication_fault_'+field)
        bad=copy.deepcopy(published);bad['archive_pointer']['sha256']='0'*64
        try:publication.read_published(PRIMARY,output,publication=bad,data_root=D,sealer=sealer,
            contract=contract,row=None,source_raw=None,parent_reader=None)
        except ValueError:faults.append('pointer_bytes')
        else:raise ValueError('accepted_pointer_fault')
        try:publication.copy_complete(PRIMARY,PRIMARY)
        except ValueError:faults.append('overwrite_original')
        else:raise ValueError('accepted_original_overwrite')
        after,after_total=transport.inventory(PRIMARY,8*1024**3,50000)
        support.need(len(faults)==4 and before==after and total==after_total,'all_faults_rejected_original_archive_unchanged')
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            publication_copy_seal_quantity_probe_path_qualified=True,whole_copy=copied,
            actual_closed_archive_copy_verified=True,publication=support.ref(ctx.out/'publication.json'),
            diagnostic_reading=reading,publication_faults_rejected=faults,original_archive_unchanged=True,
            publication_source=support.record(OWN/'p8_activity_publication.py'),
            full_scientific_TrainCal_reading_still_required=True,scientific_dispatch_admitted=False)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
