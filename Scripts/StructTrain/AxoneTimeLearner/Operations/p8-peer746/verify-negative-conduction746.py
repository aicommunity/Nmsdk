"""Independent read-only verification of the negative745 archive and ledger."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sqlite3
import sys
from types import SimpleNamespace
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer746-source-01';sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_peer_closed_transport as transport
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_negative745_independent746' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','new_claims_allowed','new_reservations_allowed','quantity_commit_allowed')),
    'independent_read_only746')
ctx=support.PeerControl(746,Path(__file__),P,source_files=10)
OUT=D/'Reviews/p8-conduction746-negative-independent-01';PRIOR=D/'Reviews/p8-conduction745-negative-archive-01'
ATTEMPT='p8-conduction740-n15-span50-r01-hetero-teacher-plastic-d1-01';ARCHIVE=D/'NativeChecks'/ATTEMPT
PRIMARY=D/'Reviews/p8-conduction740-first-reference-01'
def worker():
    value=dict(complete=False,models_executed=False,Native_executed=False,new_claims_created=False,new_reservations_created=False,
        quantity_commit_repeated=False,whole_D1_execution_accepted=False,cleanup_accepted=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        raw='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-negative-archive745/'
        for name,path in [('owner.json',C/'p8-peer745-aqua3060-01/owner.json'),
            ('verification.json',C/'p8-peer745-aqua3060-01/verification.json'),
            ('pointer.archive.json',D/'Seals'/ATTEMPT/'pointer.archive.json'),
            ('audit/original-primary-inventory.json',PRIOR/'original-primary-inventory.json'),
            ('audit/archive-controls.json',PRIOR/'archive-controls.json'),('audit/quantity-settlement.json',PRIOR/'quantity-settlement.json')]:
            support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],raw+name),'exact_closed745_'+name)
        proof=support.read(C/'p8-peer745-aqua3060-01/verification.json')
        support.need(support.natural(support.read(C/'p8-peer745-aqua3060-01/owner.json')) and proof['complete'] is proof['quantity_settled'] is True and
            proof['whole_D1_execution_accepted'] is proof['cleanup_accepted'] is False,'closed745_preserved_failure')
        source=C/'p8-peer745-source-01';descriptor=support.read(source/'source.json')
        support.need(descriptor['root_commit']=='38867e44ca784420fc1c28e50cdb553462667fa5' and len(descriptor['files'])==9,'actual745_source_identity')
        for row in descriptor['files']:
            support.need((source/row['name']).read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],row['workspace_path']),'every745_source_blob')
        inventory=support.read(PRIOR/'original-primary-inventory.json')
        support.need(transport.inventory(PRIMARY,512*1024**2,10000)[0]==inventory and
            all(support.record(ARCHIVE/name)==row for name,row in inventory.items()),'all_primary_and_archived_members_identical')
        sealer=support.load('independent746_sealer',OWN/'Seal-Server15Attempt.py')
        pointer=D/'Seals'/ATTEMPT/'pointer.archive.json'
        args=SimpleNamespace(data_root=D,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',maximum_bytes=1024**3,maximum_files=10000,verify_pointer=pointer)
        with redirect_stdout(io.StringIO()):sealer.verify(args)
        saved=support.read(pointer);status=sealer.terminal(ARCHIVE,'native')
        support.need(status==saved['status']==proof['archive_status'] and status['assertion_status']=='failed' and
            status['whole_D1_execution_accepted'] is status['cleanup_accepted'] is False,'no_failure_promoted')
        controls=support.read(PRIOR/'archive-controls.json')
        support.need(controls['complete'] is True and len(set(controls['controls']))==6,'six_actual_fault_controls_preserved')
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        pool=DiskCapacity(C/'bound-runtime-control-primary-capacity-v1')
        ticket=support.read(PRIMARY/'first-native-claim.json')['capacity_admission']['ticket']
        uri=(pool.directory/'capacity.sqlite3').as_uri()+'?mode=ro'
        with sqlite3.connect(uri,uri=True,timeout=10) as db:
            db.row_factory=sqlite3.Row
            row=db.execute('SELECT * FROM allocations WHERE token=?',(ticket['token'],)).fetchone()
            support.need(row is not None and row['attempt_id']==ATTEMPT and row['state']=='committed' and
                row['actual']==saved['total_bytes']==47319883 and json.loads(row['closure_record'])==saved and
                json.loads(row['ticket_record'])==support.record(row['ticket_path']),'same_original741_committed_allocation')
            ledger=dict(token=row['token'],attempt_id=row['attempt_id'],state=row['state'],actual_bytes=row['actual'],
                ticket_record=json.loads(row['ticket_record']),database_open_mode='read_only',quantity_commit_performed=False)
        support.save(OUT/'ledger-reading.json',ledger)
        with redirect_stdout(io.StringIO()):sealer.verify(args)
        support.need(transport.inventory(PRIMARY,512*1024**2,10000)[0]==inventory,'original_primary_unchanged_after_independent_reading')
        value.update(complete=True,producer_root=own['root_commit'],archive_pointer=support.ref(pointer),archive_status=status,
            archive_bytes=saved['total_bytes'],original_ticket_ledger_verified=True,all_original_and_archive_members_read=True,
            ledger_reading=support.ref(OUT/'ledger-reading.json'))
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value);support.save(OUT/'verification.json',value)
    return 0 if value['complete'] else 1
if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())