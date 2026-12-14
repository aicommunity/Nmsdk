"""Qualify byte and ordinal alignment on the closed teacher pair."""
from pathlib import Path
import sys, traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer826-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
need(P['kind']=='axone_P8_pairs826' and P['node']=='AQUA3060' and
     P['limits']==dict(memory_bytes=2147483648,maximum_processes=16,maximum_wall_seconds=900) and
     P['indices']==[0,4,34,64,94,124] and all(P[k] is False for k in ('Native_allowed','models_allowed',
        'new_claims_allowed','new_tickets_allowed','partial_classification_allowed')),'qualification_only')
ctx=support.PeerControl(826,Path(__file__),P,source_files=14)
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')


def worker():
    v=dict(complete=False,models_executed=False,classification_evaluated=False,
           partial_run_accepted=False,negative_controls=[],observations=[])
    try:
        own,_=ctx.declaration()
        import p8_cohort_independent_reading as context_reader
        import p8_sealed_window_diagnostic as diagnostic
        folder=support.C/'p8-reader607-context-frozen-01'
        need(support.record(folder/'verification.json')['sha256']==P['context_proof'] and
             support.record(folder/'owner.json')['sha256']==P['context_owner'] and
             support.natural(support.read(folder/'owner.json')),'context')
        context_reader.load_reader_context(folder/'modules',support.read(folder/'verification.json')['records'])
        import p8_paired_train as pairs
        import copy
        blob=lambda path:ctx.blob(ctx.receiver/'Bin',own['bin_commit'],path)
        base='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-fixture802-closed/'
        proof=diagnostic.read_json(blob(base+'verification.json'))
        need(proof['complete'] and support.natural(diagnostic.read_json(blob(base+'owner.json'))),'known_reference')
        refs={r['span_ms']:r for r in proof['cases']}
        import p8_train_closure as closure
        policy=diagnostic.read_json(blob('Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/operations-v1/read-full-peer-activity728.json'))
        pin=policy['activity_binding_record']
        import p8_bounded_pair as paired
        archives=[diagnostic.SealedWindows(D,*q,support) for q in P['teacher']]
        raw=list(map(blob,P['prototypes']))
        files=list(map(blob,P['actual']))
        for seq in [archives[::-1], archives[:1]]:
            try:paired.review(seq,50,'teacher','MINIPC',raw,files,refs[50])
            except ValueError as exc:
                need(str(exc).endswith('sealed_order'),'wrong_rejection')
                v['negative_controls'].append('rejected_order_or_missing')
            else:raise ValueError('accepted_unpaired')
        result=paired.review(archives,50,'teacher','MINIPC',raw,files,refs[50])
        prefix='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-pairs818-closed/'
        previous=diagnostic.read_json(blob(prefix+'verification.json'))
        need(previous['complete'] and support.natural(diagnostic.read_json(blob(prefix+'owner.json'))),'known_reading')
        need(result['contrast_status']=='diagnostic_only' and all(result[k]==previous[k] for k in
            ('contrasts','observations','declaration')),'unchanged_contrasts')
        for run in result['runs']:
            need(run['producer_complete'] and all(x['natural'] for x in run['actors'].values()),'known_closure')
            for phase,count in [('Train',1),('Joint',1),('Cal',51)]:
                q=run['coverage']['phases'][phase]
                need(q['byte_verified']==count and q['incomplete']==q['rejected']==0,'known_coverage')
        v.update(result)
        ctx.declaration()
        v.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'])
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
