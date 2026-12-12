"""Read both closed activity publications with the frozen full646 reader."""
import importlib.util
import json
from pathlib import Path
import sys
import time
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer728-source-01'
PUB=C/'p8-peer727-aqua3060-01'
OUT=D/'Reviews/p8-activity728-full-reading-01'
sys.path.insert(0,str(OWN))
spec=importlib.util.spec_from_file_location('activity728_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_full_MINIPC_activity_reader' and P['Native_allowed'] is
    P['new_claims_allowed'] is P['new_tickets_allowed'] is False,'full_reader_no_execution_authority')
ctx=support.PeerControl(728,Path(__file__),P,source_files=14)
BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/'
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/'


def worker():
    value=dict(complete=False,Native_executed=False,new_reservations_created=False,new_claims_created=False,
        full_TrainCal_data_semantics_complete=False,independent_Test_performed=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        import p8_activity_peer_archive as contract
        import p8_activity_publication as publication
        import p8_peer_closed_transport as transport
        import p8_server15_cohost_resources as actors
        import p8_interleaved_reader_context as loader
        contract.validate_profile(P)
        # Pin the actual central publisher, including its original finite Git
        # sources, rather than accepting a matching PID or a publication file.
        pub_scope=RAW+'p8-publisher727-startup/'
        for name in ('publisher-preflight.json','owned-job/request.json','owned-job/owned-process.json','owned-job/limits-before-exec.json'):
            support.need((PUB/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],pub_scope+name),
                'same_actual_publisher_startup_receipts')
        publisher_source=json.loads(ctx.blob(ctx.receiver/'Bin',own['bin_commit'],pub_scope+'source.json'))
        publisher_own=C/'p8-peer727-source-01'
        support.need((publisher_own/'source.json').read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],pub_scope+'source.json') and
            (publisher_own/'protocol.json').read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],pub_scope+'protocol.json') and
            publisher_source['root_commit']==P['publisher_source_root'] and
            publisher_source['bin_commit']==P['publisher_source_bin'] and len(publisher_source['files'])==10,
            'exact_actual_central_publisher_source_and_policy')
        pack=publisher_own/'root.pack';declared=next(r for r in publisher_source['packs'] if r['repository_path']=='')
        support.need(support.record(pack)=={k:declared[k] for k in ('bytes','sha256')} and declared['bytes']<=1024**2,
            'pinned_finite_original_publisher_Git_pack')
        with pack.open('rb') as stream:ctx.command('-C',str(ctx.receiver),'index-pack','--stdin',stdin=stream)
        for row in publisher_source['files']:
            actual=publisher_own/row['name']
            support.need(support.record(actual)=={k:row[k] for k in ('bytes','sha256')} and
                actual.read_bytes()==ctx.blob(ctx.receiver,publisher_source['root_commit'],row['workspace_path']),
                'all10_executed_central_publisher_sources')
        context=C/'p8-reader646-context-frozen-01'
        support.need((context/'module-inventory.json').read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
            BASE+'interleaved-reader-context-v1/context646.json'),'exact_frozen646_inventory')
        for name in ('verification.json','owner.json'):
            path=C/'p8-peer646-aqua3060-01'/name
            support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+'p8-context646/'+name),
                         'actual_closed646_qualification')
        qualification=support.read(C/'p8-peer646-aqua3060-01/verification.json')
        support.need(qualification['complete'] is True and qualification['tests_run']==55 and
            support.natural(support.read(C/'p8-peer646-aqua3060-01/owner.json')),'full_qualified646_namespace')
        records=support.read(context/'module-inventory.json')['records']
        loader.load_reader_context(context/'modules',records);parent=sys.modules['p8_scientific_parent_reading']
        binding_path=OWN/'qualified-activity-binding.json'
        binding_path.write_bytes(ctx.blob(ctx.receiver/'Bin',own['bin_commit'],BASE+'activity-execution-bindings-v1/actual722723.json'))
        binding=contract.bindings(binding_path)
        queue=json.loads(ctx.blob(ctx.receiver/'Bin',own['bin_commit'],BASE+'operations-v1/activity20-queue-v1.json'))
        rows={r['case_id']:r for r in queue['cases']};sources={}
        for expected in binding['cases']:
            row=rows[expected['case_id']]
            sources[row['case_id']]=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],row['source']['workspace_path'])
        sealer=support.load('activity728_sealer',OWN/'Seal-Server15Attempt.py')
        identity=P['publisher_identity'];limits=dict(memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=144000)
        observed=actors.actor(PUB/'owned-job',identity,limits)
        support.save(ctx.out/'reader-preflight.json',dict(complete=True,Native_executed=False,modules=25,
            full_sequential_reader=str(Path(parent.__file__)),publisher=observed,cases=2,
            context_inventory=support.ref(context/'module-inventory.json')))
        deadline=time.monotonic()+147600;done={};last=0.
        while len(done)<2:
            support.need(time.monotonic()<deadline,'reading_wait_timeout_is_not_replay_authority')
            for expected in binding['cases']:
                attempt=expected['attempt_id'];path=PUB/attempt/'publication.json'
                if attempt in done or not path.is_file():continue
                try:published=transport.read(path)
                except json.JSONDecodeError:continue
                output=OUT/attempt;output.mkdir(exist_ok=False)
                try:
                    result=publication.read_published(D/'NativeChecks'/attempt,output,publication=published,data_root=D,
                        sealer=sealer,contract=contract,row=rows[expected['case_id']],
                        source_raw=sources[expected['case_id']],parent_reader=parent)
                    done[attempt]=dict(complete=True,reading=result)
                except Exception:done[attempt]=dict(complete=False,error=traceback.format_exc())
                support.save(ctx.out/(attempt+'-reading.json'),done[attempt])
            if len(done)==2:break
            observed=actors.actor(PUB/'owned-job',identity,limits)
            support.need(observed['state']!='closed','publisher_closed_before_all_publications_no_replay_authority')
            if time.monotonic()-last>=60:
                last=time.monotonic();raw=(json.dumps(dict(utc_unix=time.time(),read_cases=list(done),publisher=observed))+'\n').encode()
                support.need(len(raw)<=32768,'bounded_reader_wait_observation')
                with (ctx.out/'progress.jsonl').open('ab') as stream:stream.write(raw)
            time.sleep(10)
        support.need(all(support.record(context/'modules'/name)==record for name,record in records.items()),
                     'all25_frozen_reader_bytes_unchanged')
        value.update(complete=all(v['complete'] for v in done.values()),producer_root=own['root_commit'],
            producer_bin=own['bin_commit'],cases=done,
            full_TrainCal_data_semantics_complete=all(v.get('reading',{}).get('data_semantics_complete',False) for v in done.values()))
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
