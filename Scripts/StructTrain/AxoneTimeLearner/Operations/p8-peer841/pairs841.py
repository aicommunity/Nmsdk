"""Read one closed archived pair at predeclared Train ordinals."""
from pathlib import Path
import sys, traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer841-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
need(P['kind']=='axone_P8_pairs841' and P['node']=='AQUA3060' and
     P['limits']==dict(memory_bytes=2147483648,maximum_processes=16,maximum_wall_seconds=3600) and
     P['indices']==[0,4,34,64,94,124] and all(P[k] is False for k in ('Native_allowed','models_allowed',
        'new_claims_allowed','new_tickets_allowed','partial_classification_allowed')),'qualification_only')
ctx=support.PeerControl(841,Path(__file__),P,source_files=14)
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
        policy=diagnostic.read_json(blob('Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/operations-v1/read-full-activity702.json'))
        pin=policy['activity_binding_record']
        import p8_bounded_pair as paired
        archives=[diagnostic.SealedWindows(D,*q,support) for q in P['archives']]
        raw=list(map(blob,P['prototypes']))
        files=list(map(blob,P['actual']))
        prefix='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-pairs826-closed/'
        previous=diagnostic.read_json(blob(prefix+'verification.json'))
        need(previous['complete'] and previous['contrast_status']=='diagnostic_only' and
             support.natural(diagnostic.read_json(blob(prefix+'owner.json'))),'known_reading')
        result=paired.review(archives,P['span'],P['mode'],P['execution_node'],raw,files,refs[P['span']],pin)
        out=D/'Reviews/p8-pair841-01'
        out.mkdir(exist_ok=False)
        v['full_diagnostic']=support.save(out/'diagnostic.json',result)
        v.update({k:q for k,q in result.items() if k!='observations'})
        v.pop('observations',None)
        ctx.declaration()
        v.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'])
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
