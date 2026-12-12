"""Confirm original closure evidence on four sealed 50 ms archives."""
from pathlib import Path
import sys, traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer818-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
need(P['kind']=='axone_P8_pairs818' and P['node']=='AQUA3060' and
     P['limits']==dict(memory_bytes=2147483648,maximum_processes=16,maximum_wall_seconds=900) and
     P['indices']==[0,4,34,64,94,124] and all(P[k] is False for k in ('Native_allowed','models_allowed',
        'new_claims_allowed','new_tickets_allowed','partial_classification_allowed')),'qualification_only')
ctx=support.PeerControl(818,Path(__file__),P,source_files=12)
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
        v['closures']=[]
        for key in ('closed','teacher'):
            archives=[diagnostic.SealedWindows(D,*q,support) for q in P[key]]
            for a in archives:
                row=closure.closed_run(a,'teacher' if key=='teacher' else 'activity','MINIPC',pin)
                need(row['producer_complete'] and all(x['natural'] for x in row['actors'].values()),'known_closure')
                v['closures'].append(row)
                for tag,mode,node,bad in [('wrong_node','teacher','AQUA3060',pin),('wrong_binding','activity','MINIPC',{})]:
                    if tag=='wrong_binding' and key!='closed':continue
                    try:closure.closed_run(a,mode,node,bad)
                    except ValueError as exc:
                        need(str(exc).endswith('node' if tag=='wrong_node' else 'consumer_pinned_execution_binding'),'exact_rejection')
                        v['negative_controls'].append(tag)
                    else:raise ValueError('accepted_'+tag)
        raw=list(map(blob,P['prototypes']))
        files=list(map(blob,P['actual']))
        result=pairs.read_pair(archives,50,'hetero','teacher',raw,files,refs[50])
        v.update(result)
        need(result['contrasts'][0]['matched'] and all(not x['matched'] for x in result['contrasts'][1:]),
             'one_reference_only')
        for s in result['observations']:
            need(s[0]['delay_grid_ticks']==[100,140,220,40] and s[0]['observed']['terminal_counts']==[5]*4,
                 'known_teacher_baseline')
        ctx.declaration()
        v.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'])
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
