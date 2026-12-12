"""Compare frozen and plastic declarations plus two closed activity50 windows."""
from pathlib import Path
import sys, traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer817-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
need(P['kind']=='axone_P8_pairs817' and P['node']=='AQUA3060' and
     P['limits']==dict(memory_bytes=2147483648,maximum_processes=16,maximum_wall_seconds=900) and
     P['indices']==[0,4,34,64,94,124] and all(P[k] is False for k in ('Native_allowed','models_allowed',
        'new_claims_allowed','new_tickets_allowed','partial_classification_allowed')),'qualification_only')
ctx=support.PeerControl(817,Path(__file__),P,source_files=10)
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
        need(len(refs)==5 and len(P['configurations'])==6 and list(pairs.POINTS)==P['indices'],'scope')
        v['declarations']=[]
        roster=[[q[0] for q in P['closed']]]+P['paired_attempts']
        for i,params in enumerate(P['configurations']):
            raw=[blob(x) for x in P['prototypes'][2*i:2*i+2]]
            files=[blob(x) for x in P['actual'][2*i:2*i+2]]
            cases=list(map(diagnostic.read_json,files))
            info=pairs.declarations(*params,raw,cases,refs[params[0]])
            need(info['attempts']==roster[i],'exact_roster')
            v['declarations'].append(info)
            if i==0:control=(params,raw,files)
        archives=[diagnostic.SealedWindows(D,*q,support) for q in P['closed']]
        params,raw,files=control
        result=pairs.read_pair(archives,*params,raw,files,refs[50])
        v.update(result)
        first=result['contrasts'][0]
        need(first['matched'] and first['spread_delta_ticks'] is None and first['terminal_counts']==[[5]*4]*2
             and first['delay_delta_ticks']==[0]*4 and first['output_counts']==[0,0] and
             not any(r['matched'] for r in result['contrasts'][1:]),'one_known_pair')
        left,right=result['observations']
        for name,reason in [('source_sha256','source_and_receiver'),('receiver_sha256','source_and_receiver'),
                            ('tree_sha256','initial_tree'),('delay_grid_ticks','initial_tree'),('index','schedule')]:
            bad=copy.deepcopy(right)
            bad[0][name]=None
            try:pairs.compare(left,bad)
            except ValueError as exc:
                need(str(exc).endswith(reason),'unexpected_rejection')
                v['negative_controls'].append(name)
            else:raise ValueError('accepted_'+name)
        bad=copy.deepcopy(right)
        bad[0]['observed']['source_ticks'][0]+=1
        try:pairs.compare(left,bad)
        except ValueError as exc:
            need(str(exc).endswith('source_and_receiver'),'wrong_grid_rejection')
            v['negative_controls'].append('changed_source_tick')
        else:raise ValueError('accepted_tick')
        ctx.declaration()
        v.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'])
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
