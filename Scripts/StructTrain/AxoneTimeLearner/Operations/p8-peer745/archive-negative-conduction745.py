"""Retain and settle original closed740 failure; never execute a model."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer745-source-01';sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_peer_closed_transport as transport
P=support.read(OWN/'protocol.json');GIB=1024**3
support.need(P['kind']=='axone_P8_negative740_archive745' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','new_claims_allowed','new_reservations_allowed')),'metadata_only745')
ctx=support.PeerControl(745,Path(__file__),P,source_files=9)
OUT=D/'Reviews/p8-conduction745-negative-archive-01';PRIMARY=D/'Reviews/p8-conduction740-first-reference-01'
ATTEMPT='p8-conduction740-n15-span50-r01-hetero-teacher-plastic-d1-01';ARCHIVE=D/'NativeChecks'/ATTEMPT
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-conduction740743-closed/'
CONFIG='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/conduction-diagnostics-v1/D1-span50-r01-hetero-teacher-plastic-inputs.json'
def cp(source,target):transport.copy_new(source,target,support.record(source))
def worker():
    value=dict(complete=False,models_executed=False,Native_executed=False,new_claims_created=False,new_reservations_created=False,
        quantity_settled=False,whole_D1_execution_accepted=False,cleanup_accepted=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        controller=C/'p8-peer740-aqua3060-01';source=C/'p8-peer740-source-01'
        for stage in (740,743):
            for name in ('owner.json','verification.json'):
                path=C/('p8-peer'+str(stage)+'-aqua3060-01')/name
                support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+str(stage)+'/'+name),'exact_closed_source')
        support.need(support.natural(support.read(C/'p8-peer743-aqua3060-01/owner.json')) and
            support.read(C/'p8-peer743-aqua3060-01/verification.json')['complete'] is True,'accepted_retained_reading')
        owner=support.read(controller/'owner.json')
        support.need(owner['all_processes_closed'] is True and owner['descendants_terminated'] is False and owner['returncode']==1,
            'closed_original_negative740')
        descriptor=support.read(source/'source.json')
        support.need(descriptor['root_commit']=='3dcd8cc0613aa16e397292505e6414c902afe50d' and len(descriptor['files'])==5,'original740_descriptor')
        for row in descriptor['files']:
            support.need((source/row['name']).read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],row['workspace_path']),'every_original_source_Git_blob')
        inventory,total=transport.inventory(PRIMARY,512*1024**2,10000)
        prior=support.read(D/'Reviews/p8-conduction743-retained-reading-01/closed-primary-inventory.json')
        support.need(inventory==prior and not ARCHIVE.exists(),'same743_whole_primary_and_fresh_archive')
        ARCHIVE.mkdir()
        for name,row in inventory.items():transport.copy_new(PRIMARY/name,ARCHIVE/name,row)
        for name,row in transport.inventory(controller/'owned-job',16*1024**2,128)[0].items():
            transport.copy_new(controller/'owned-job'/name,ARCHIVE/'controller'/name,row)
        context=ARCHIVE/'execution-context';context.mkdir()
        for name in [row['name'] for row in descriptor['files']]+['source.json','protocol.json','source-packet-verification.json']:cp(source/name,context/name)
        raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],CONFIG)
        with (context/'configuration.json').open('xb') as stream:stream.write(raw)
        config=json.loads(raw);runtime=support.read(config['runtime_manifest']['path']);cp(config['runtime_manifest']['path'],context/'runtime.json')
        for row in [runtime['executable'],runtime['app_ini'],*runtime['resolved_libraries'],*runtime['runtime_auxiliary_files'].values()]:
            cp(row['path'],ARCHIVE/'runtime'/Path(row['path']).name)
        support.save(OUT/'original-primary-inventory.json',inventory)
        support.save(ARCHIVE/'result.json',dict(kind='axone_P8_passive_conduction_D1_negative_case',schema_version=1,
            attempt_id=ATTEMPT,execution_node='AQUA3060',origin=str(PRIMARY),archival_producer_root=own['root_commit'],
            original_primary_inventory=support.ref(OUT/'original-primary-inventory.json'),whole_D1_execution_accepted=False))
        contract=support.load('negative745_contract',OWN/'p8_conduction_negative_archive.py');status=contract.terminal(ARCHIVE)
        original_read=contract.read;controls=[]
        faults=[('fake_success','verification.json',lambda d:d.update(complete=True)),
            ('wrong_origin','result.json',lambda d:d.update(origin='E:/wrong')),
            ('wrong_node','result.json',lambda d:d.update(execution_node='MINIPC')),
            ('wrong_claim','first-native-claim.json',lambda d:d.update(physical_execution_sha256='0'*64)),
            ('wrong_budget','native-gate/process/request.json',lambda d:d.update(memory_bytes=4*GIB)),
            ('wrong_reason','native-gate/native/P8ConductionPassiveDiagnostic/study.json',lambda d:d.update(reason='other'))]
        for name,relative,change in faults:
            def faulty(path,relative=relative,change=change):
                document=original_read(path)
                if Path(path)==ARCHIVE/relative:change(document)
                return document
            contract.read=faulty
            try:
                try:contract.terminal(ARCHIVE)
                except ValueError:controls.append(name)
                else:raise RuntimeError('negative archive fault accepted: '+name)
            finally:contract.read=original_read
        support.need(len(controls)==6,'six_actual_negative_archive_faults_rejected')
        support.save(OUT/'archive-controls.json',dict(complete=True,controls=controls,primary_modified=False))
        sealer=support.load('negative745_sealer',OWN/'Seal-Server15Attempt.py')
        support.need(sealer.terminal(ARCHIVE,'native')==status,'actual_negative_dispatch')
        args=dict(data_root=D,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',maximum_bytes=GIB,maximum_files=10000)
        pointer=D/'Seals'/ATTEMPT/'pointer.archive.json'
        with redirect_stdout(io.StringIO()):
            sealer.seal(SimpleNamespace(**args,attempt=ARCHIVE,role='native',seal_id=ATTEMPT))
            sealer.verify(SimpleNamespace(**args,verify_pointer=pointer))
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        pool=DiskCapacity(C/'bound-runtime-control-primary-capacity-v1');ticket=support.read(PRIMARY/'first-native-claim.json')['capacity_admission']['ticket']
        saved=support.read(pointer);settlement=pool.commit_closed(ticket['token'],saved['total_bytes'],saved)
        value['quantity_settled']=True
        support.need(settlement['exceeded_reservation'] is settlement['over_capacity'] is False,'original741_ticket_within_capacity')
        support.save(OUT/'quantity-settlement.json',dict(complete=True,settlement=settlement,pointer=support.ref(pointer)))
        support.need(transport.inventory(PRIMARY,512*1024**2,10000)[0]==inventory,'original_primary_unchanged')
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],archive_pointer=support.ref(pointer),
            archive_status=status,archive_files=saved['file_count'] if 'file_count' in saved else None,archive_bytes=saved['total_bytes'])
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value);support.save(OUT/'verification.json',value)
    return 0 if value['complete'] else 1
if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())