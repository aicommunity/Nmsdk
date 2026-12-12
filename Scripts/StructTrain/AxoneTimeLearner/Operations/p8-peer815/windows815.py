"""Check a fixed schedule on an already closed one-window case."""
from pathlib import Path
import sys, traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer815-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
need(P['kind']=='axone_P8_individual_windows815' and P['node']=='AQUA3060' and
     P['limits']==dict(memory_bytes=2147483648,maximum_processes=16,maximum_wall_seconds=900) and
     P['indices']==[0,4,34,64,94,124] and all(P[k] is False for k in ('Native_allowed','models_allowed',
        'new_claims_allowed','new_tickets_allowed','partial_classification_allowed')),'qualification_only')
ctx=support.PeerControl(815,Path(__file__),P,source_files=9)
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
        tr=diagnostic.SealedWindows(D,*P['train'],support)
        import p8_train_points as points
        need(list(points.POINTS)==P['indices'],'schedule')
        result=points.read_points(tr,50,'activity_plastic','uniform')
        v['observations']=result
        first=result[0]
        need(first['state']=='read' and first['observed']['terminal_counts']==[5]*4 and
             first['delay_grid_ticks']==[40]*4 and first['spread_ticks'] is None and
             all(x['state']=='absent' for x in result[1:]),'known_one_window')
        for i in (-1,1,3,33,125,127,128,False):
            try:points.purpose(i)
            except ValueError as exc:
                need(str(exc)=='closed_window_fixed_point','control')
                v['negative_controls'].append(i)
            else:raise ValueError('unexpected_point')
        v['selected_files']=len(tr.verify_after())
        ctx.declaration()
        v.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'])
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
