"""Wait for the two exact scientific activity owners; publish each independently."""
import importlib.util
import json
from pathlib import Path
import sys
import time
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer701-source-01'
sys.path.insert(0,str(OWN))
spec=importlib.util.spec_from_file_location('publication701_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_actual_activity_closed_publication' and P['Native_allowed'] is
    P['new_claims_allowed'] is P['new_tickets_allowed'] is False and P['maximum_wait_seconds']==129600,
    'specific_actual_pair_no_model_execution')
ctx=support.PeerControl(701,Path(__file__),P,source_files=9)
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-activity700/'
BIND='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/activity-execution-bindings-v1/actual698699.json'


def worker():
    result=dict(complete=False,Native_executed=False,new_reservations_created=False,new_claims_created=False,
        scientific_reading_complete=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration()
        import p8_activity_case_archive as contract
        import p8_activity_publication as publication
        import p8_server15_cohost_resources as actors
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        for name in ('verification.json','owner.json','bindings.json'):
            path=C/'p8-peer700-aqua3060-01'/name
            support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+name),'exact_actual_closed700_binding')
        support.need(support.read(C/'p8-peer700-aqua3060-01/verification.json')['complete'] is True and
            support.natural(support.read(C/'p8-peer700-aqua3060-01/owner.json')),'actual_positive700_binding')
        binding_path=OWN/'qualified-activity-binding.json'
        binding_raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],BIND)
        support.need(binding_raw==(C/'p8-peer700-aqua3060-01/bindings.json').read_bytes(),'exact_published_actual_binding')
        binding_path.write_bytes(binding_raw);binding=contract.bindings(binding_path)
        for expected in binding['cases']:contract.immutable_scope(Path(expected['origin_primary']),expected)
        sealer=support.load('activity701_sealer',OWN/'Seal-Server15Attempt.py')
        pool=DiskCapacity(C/'p8-activity691-capacity-v1');published={};deadline=time.monotonic()+129600;last=0.
        support.save(ctx.out/'publisher-preflight.json',dict(complete=True,cases=2,Native_executed=False,
            binding=support.ref(binding_path),source_root=own['root_commit'],archive_contract_source=support.record(OWN/'p8_activity_case_archive.py'),
            publication_source=support.record(OWN/'p8_activity_publication.py')))
        while len(published)<2:
            support.need(time.monotonic()<deadline,'wait_timeout_is_not_replay_authority');observed=[]
            for expected in binding['cases']:
                attempt=expected['attempt_id'];primary=Path(expected['origin_primary'])
                if attempt in published:continue
                if (primary/'owner.json').is_file() and (primary/'wrapper-result.json').is_file():
                    folder=ctx.out/attempt;folder.mkdir(exist_ok=False)
                    prepared=publication.prepare_archive(primary,data_root=D,binding_path=binding_path,contract=contract)
                    support.save(folder/'copy-result.json',prepared)
                    value=publication.seal_and_settle(Path(prepared['archive']),data_root=D,sealer=sealer,contract=contract,pool=pool)
                    support.save(folder/'publication.json',value);published[attempt]=value
                else:
                    observed.append(dict(attempt_id=attempt,owner=actors.actor(primary/'owned-job',
                        contract.actor(expected['owner_identity']),contract.OWNER)))
            if time.monotonic()-last>=60:
                last=time.monotonic();raw=(json.dumps(dict(utc_unix=time.time(),published=list(published),specific_owners=observed))+'\n').encode()
                support.need(len(raw)<=32768,'bounded_live_wait_observation')
                with (ctx.out/'progress.jsonl').open('ab') as stream:stream.write(raw)
            if len(published)<2:time.sleep(10)
        result.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],cases=published,
            all_original_jobs_closed=True,new_reservations_created=False,Native_replayed=False)
    except Exception:result['error']=traceback.format_exc()
    result['finished']=True;support.save(ctx.out/'verification.json',result)
    return 0 if result['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
