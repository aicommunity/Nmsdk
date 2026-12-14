"""Verify the archived stream inventory without scoring any incomplete attempt."""
from pathlib import Path
import sys, traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer819-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
need(P['kind']=='axone_P8_window_coverage819' and P['node']=='AQUA3060' and
     P['limits']==dict(memory_bytes=2147483648,maximum_processes=16,maximum_wall_seconds=1800) and
     len(P['controls'])==3 and all(P[k] is False for k in ('Native_allowed','models_allowed',
        'new_claims_allowed','new_tickets_allowed','partial_classification_allowed')),'qualification_only')
ctx=support.PeerControl(819,Path(__file__),P,source_files=10)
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
        import p8_window_coverage as coverage
        for i,pin in enumerate(P['controls']):
            a=diagnostic.SealedWindows(D,*pin,support)
            result=coverage.audit(a,evaluation=i==2)
            v['observations'].append(result)
            expected=({'Train':1,'Joint':1,'Cal':17},{'Train':1,'Joint':1,'Cal':51},coverage.EVAL_COUNTS)[i]
            need({k:x['byte_verified'] for k,x in result['phases'].items()}==expected and
                 all(x['rejected']==x['incomplete']==0 for x in result['phases'].values()),'known_archive_'+str(i))
        # Classification of filenames is tested separately from reading real payloads.
        for phase,local in [('Train',True),('Train',False),('Joint',False),('Cal',False),('IndependentTest',False)]:
            plan=list(coverage.plan(phase,4,local))
            names=set(plan[0].values())|set(plan[3].values())|{plan[2]['dense']}
            rows,used=coverage.group(names,phase,4,local)
            need(names==used and [state for state,_ in rows]==['candidate','absent','incomplete','candidate'],
                 'hole_and_orphan')
            v['negative_controls'].append([phase,local])
        v.update(selected_files=[x['selected_files'] for x in v['observations']])
        ctx.declaration()
        v.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'])
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
