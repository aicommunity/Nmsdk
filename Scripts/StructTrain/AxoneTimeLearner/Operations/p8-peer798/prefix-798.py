"""Offline 25 ms late-pulse necessity check, isolated from Train and Test."""
import ast, json, math, sys, traceback
from pathlib import Path
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer798-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
need(P['kind']=='axone_P8_late_inputs798' and P['node']=='AQUA3060' and
     all(P[k] is False for k in ('Native_allowed','new_claims_allowed','new_tickets_allowed','parameter_tuning_allowed')) and
     P['limits']==dict(memory_bytes=1073741824,maximum_processes=16,maximum_wall_seconds=600) and
     P['indices']==[[1,2,3,4],[1,2],[1,2,3],[1,2,4]],'only_late_pair')
ctx=support.PeerControl(798,Path(__file__),P,source_files=5)
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OUT=D/'Reviews/p8-train798-prefix-reading-01'


def worker():
    value=dict(complete=False,Native_executed=False,training_performed=False,Test_read=False,parameter_tuning_performed=False)
    try:
        own,_=ctx.declaration()
        origin=support.C/'p8-peer797-aqua3060-01'
        prefix='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-treecheck797-closed/'
        for name in ('verification.json','owner.json'):
            need((origin/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],prefix+name),'accepted_receipt')
        proof=support.read(origin/'verification.json')
        need(support.natural(support.read(origin/'owner.json')) and proof['complete'] and
             proof['closed_loop_baseline_verified'] and proof['primary_unchanged'] and
             proof['producer_root']=='3d0c62b41c8dc6c35ca44bedb377de8e2d4efe14','closed_797')
        def check():
            for r in (proof['reading'],proof['parameters']):
                need(support.record(Path(r['path']))==dict(bytes=r['bytes'],sha256=r['sha256']),'prior_data')
        check()
        # Verify the same Git source as 797 without importing its executable entry.
        path=OWN/'treecheck-797.py'
        need(support.record(path)==P['reader797'],'same_source')
        funcs={'step','segment','propagate','pulses'}
        code=ast.parse(path.read_bytes())
        defs=[n for n in code.body if isinstance(n,ast.FunctionDef) and n.name in funcs]
        need(len(defs)==4 and {n.name for n in defs}==funcs,'equations_only')
        scope=dict(support=support,math=math)
        exec(compile(ast.Module(body=defs,type_ignores=[]),str(path),'exec'),scope)
        params=support.read(Path(proof['parameters']['path']))['parameters']
        rows=[r for r in support.read(Path(proof['reading']['path']))['conditions'] if r['span_ms']==25]
        need([r['window'] for r in rows]==[0,13] and rows[0]['source']==rows[1]['source']==
             [[11,31],[428,448],[469,489],[511,531]],'exact_original_source')
        trials=[]
        for indices in P['indices']:
            xs=[0.]*30001
            for i in indices:
                a,b=rows[0]['source'][i-1]
                xs[a:b]=[1.]*(b-a)
            for row in rows:
                for mode in ('baseline','local'):
                    _,sim=scope['propagate'](xs,params,row['delays'],mode=='local')
                    ref=row[mode]
                    if len(indices)==4:
                        need(all(sim[k]==ref[k] for k in sim),'reproduced_full_reference')
                    obs=[]
                    for q,prior in zip(sim['segments'],ref['segments']):
                        pairs=q['outputs']
                        obs.append(dict(segment=q['segment'],outputs=pairs,
                            same_first_two=pairs[:2]==prior['outputs'][:2],
                            matches_retained_intervals=pairs==[prior['outputs'][i-1] for i in indices],
                            count=len(pairs),expected_count=len(indices)))
                    need(len(obs)==13 and all(q['same_first_two'] for q in obs),'earlier_events_unchanged')
                    trials.append(dict(window=row['window'],mode=mode,retained=indices,observations=obs,
                        terminals=sim['terminal_intervals'],all_counts_equal=all(q['count']==len(indices) for q in obs)))
        check();ctx.declaration()
        OUT.mkdir(exist_ok=False)
        dest=OUT/'late-inputs.json'
        support.save(dest,dict(trials=trials,original_full_source=rows[0]['source'],controls_only=True,
            prior=proof['reading'],offline_equations_only=True))
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            full_reference_checks=4,diagnostic_controls=12,reading=support.ref(dest),primary_unchanged=True)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
