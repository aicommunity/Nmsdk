"""Preserve closed760/762 and settle the original759 ticket, with no replay."""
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
OWN=C/'p8-peer763-source-01';sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_peer_closed_transport as transport
import p8_leaf_replay_archive as contract
P=support.read(OWN/'protocol.json');GIB=1024**3
support.need(P['kind']=='axone_P8_closed_D4_archive763' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','compiler_allowed','new_claims_allowed','new_reservations_allowed')),'metadata_only763')
ctx=support.PeerControl(763,Path(__file__),P,source_files=10)
OUT=D/'Reviews/p8-leaf763-closed-archive-01';PRIMARY=contract.ORIGIN
ARCHIVE=D/'NativeChecks'/contract.ATTEMPT;READING=D/'Reviews/p8-leaf762-independent-reading-01'
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-leaf760762-closed/'
CONFIG='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/conduction-diagnostics-v1/D4-span50-r01-hetero-leaf-inputs.json'


def cp(source,target):transport.copy_new(source,target,support.record(source))


def worker():
    value=dict(complete=False,models_executed=False,Native_executed=False,new_claims_created=False,
        new_reservations_created=False,quantity_settled=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        for stage in (760,762):
            control=C/('p8-peer'+str(stage)+'-aqua3060-01')
            for name in ('owner.json','verification.json'):
                support.need((control/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+str(stage)+'/'+name),'exact_closed_evidence')
            support.need(support.natural(support.read(control/'owner.json')) and support.read(control/'verification.json')['complete'] is True,
                'natural_closed760762')
        source=C/'p8-peer760-source-01';descriptor=support.read(source/'source.json')
        for row in descriptor['files']:
            support.need((source/row['name']).read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],row['workspace_path']),'all_original760_sources_in_Git')
        inventory,total=transport.inventory(PRIMARY,512*1024**2,10000)
        support.need(inventory==support.read(READING/'original-primary-inventory.json') and not ARCHIVE.exists(),'same762_primary_and_fresh_archive')
        ARCHIVE.mkdir()
        for name,row in inventory.items():transport.copy_new(PRIMARY/name,ARCHIVE/name,row)
        controller=C/'p8-peer760-aqua3060-01/owned-job'
        for name,row in transport.inventory(controller,16*1024**2,128)[0].items():
            transport.copy_new(controller/name,ARCHIVE/'controller'/name,row)
        context=ARCHIVE/'execution-context';context.mkdir()
        for name in [r['name'] for r in descriptor['files']]+['source.json','protocol.json','source-packet-verification.json']:cp(source/name,context/name)
        raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],CONFIG)
        with (context/'configuration.json').open('xb') as stream:stream.write(raw)
        config=json.loads(raw);runtime=support.read(config['runtime_manifest']['path']);cp(config['runtime_manifest']['path'],context/'runtime.json')
        for row in [runtime['executable'],runtime['app_ini'],*runtime['resolved_libraries'],*runtime['runtime_auxiliary_files'].values()]:
            cp(row['path'],ARCHIVE/'runtime'/Path(row['path']).name)
        audit=ARCHIVE/'independent-reading';audit.mkdir()
        for name,row in transport.inventory(READING,16*1024**2,128)[0].items():transport.copy_new(READING/name,audit/name,row)
        cp(C/'p8-peer762-aqua3060-01/owner.json',audit/'reader-owner.json')
        support.save(ARCHIVE/'result.json',dict(kind='axone_P8_detached_leaf_D4_case',schema_version=1,
            attempt_id=contract.ATTEMPT,execution_node='AQUA3060',origin=str(PRIMARY),archival_producer_root=own['root_commit']))
        status=contract.terminal(ARCHIVE);original_read=contract.read;controls=[]
        faults=[('wrong_origin','result.json',lambda d:d.update(origin='E:/wrong')),
            ('wrong_node','result.json',lambda d:d.update(execution_node='MINIPC')),
            ('wrong_producer','verification.json',lambda d:d.update(producer_root='0'*40)),
            ('forbidden_training','verification.json',lambda d:d.update(full_training_executed=True)),
            ('wrong_claim','first-native-claim.json',lambda d:d.update(physical_execution_sha256='0'*64)),
            ('missing_B','native-gate/native/P8ConductionLeafReplayDiagnostic/study.json',lambda d:d.update(B_executed=False))]
        for label,relative,change in faults:
            def faulty(path,relative=relative,change=change):
                document=original_read(path)
                if Path(path)==ARCHIVE/relative:change(document)
                return document
            contract.read=faulty
            try:
                try:contract.terminal(ARCHIVE)
                except ValueError:controls.append(label)
                else:raise RuntimeError('D4 archive fault accepted: '+label)
            finally:contract.read=original_read
        support.need(len(controls)==6,'six_actual_archive_controls_rejected')
        support.save(OUT/'archive-controls.json',dict(complete=True,controls=controls,primary_modified=False))
        sealer=support.load('leaf763_sealer',OWN/'Seal-Server15Attempt.py')
        support.need(sealer.terminal(ARCHIVE,'native')==status,'qualified_D4_sealer_route')
        args=dict(data_root=D,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',maximum_bytes=GIB,maximum_files=10000)
        pointer=D/'Seals'/contract.ATTEMPT/'pointer.archive.json'
        with redirect_stdout(io.StringIO()):
            sealer.seal(SimpleNamespace(**args,attempt=ARCHIVE,role='native',seal_id=contract.ATTEMPT))
            sealer.verify(SimpleNamespace(**args,verify_pointer=pointer))
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        pool=DiskCapacity(C/'bound-runtime-control-primary-capacity-v1');ticket=support.read(PRIMARY/'first-native-claim.json')['capacity_admission']['ticket']
        saved=support.read(pointer);settlement=pool.commit_closed(ticket['token'],saved['total_bytes'],saved);value['quantity_settled']=True
        support.need(settlement['exceeded_reservation'] is settlement['over_capacity'] is False,'original759_ticket_within_quantity')
        uri=(pool.directory/'capacity.sqlite3').as_uri()+'?mode=ro'
        with sqlite3.connect(uri,uri=True,timeout=10) as db:
            db.row_factory=sqlite3.Row;row=db.execute('SELECT * FROM allocations WHERE token=?',(ticket['token'],)).fetchone()
            support.need(row is not None and row['attempt_id']==contract.ATTEMPT and row['state']=='committed' and
                row['actual']==saved['total_bytes'] and json.loads(row['closure_record'])==saved,'read_back_same759_committed_allocation')
        support.save(OUT/'quantity-settlement.json',dict(complete=True,settlement=settlement,pointer=support.ref(pointer),ledger_read_back=True))
        support.need(transport.inventory(PRIMARY,512*1024**2,10000)[0]==inventory,'original_primary_unchanged')
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],archive_pointer=support.ref(pointer),
            archive_status=status,archive_bytes=saved['total_bytes'],new_models_executed=False)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    if OUT.is_dir():support.save(OUT/'verification.json',value)
    return 0 if value['complete'] else 1
if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
