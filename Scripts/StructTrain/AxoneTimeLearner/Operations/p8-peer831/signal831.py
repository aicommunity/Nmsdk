"""Decompose the measured feedback increments without assuming an edit journal."""
from pathlib import Path
import sys, traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer831-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
need(P['kind']=='axone_P8_pairs831' and P['node']=='AQUA3060' and
     P['limits']==dict(memory_bytes=2147483648,maximum_processes=16,maximum_wall_seconds=5400) and
     P['indices']==[4,34,64,94] and all(P[k] is False for k in ('Native_allowed','models_allowed',
        'new_claims_allowed','new_tickets_allowed','partial_classification_allowed')),'qualification_only')
ctx=support.PeerControl(831,Path(__file__),P,source_files=8)
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')


def worker():
    v=dict(complete=False,models_executed=False,classification_evaluated=False,
           partial_run_accepted=False,summaries=[],errors=[])
    try:
        own,_=ctx.declaration()
        import p8_cohort_independent_reading as context_reader
        import p8_sealed_window_diagnostic as diagnostic
        folder=support.C/'p8-reader607-context-frozen-01'
        need(support.record(folder/'verification.json')['sha256']==P['context_proof'] and
             support.record(folder/'owner.json')['sha256']==P['context_owner'] and
             support.natural(support.read(folder/'owner.json')),'context')
        context_reader.load_reader_context(folder/'modules',support.read(folder/'verification.json')['records'])
        import math
        from p8_local_feedback_reading import read_feedback_window
        base='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-pairs829-closed/'
        blob=lambda path:ctx.blob(ctx.receiver/'Bin',own['bin_commit'],base+path)
        proof=diagnostic.read_json(blob('verification.json'))
        need(proof['complete'] and support.natural(diagnostic.read_json(blob('owner.json'))) and
             [q['span'] for q in proof['pairs']]==[25,100,200,480],'prior')
        out=D/'Reviews/p8-signal831-01'
        out.mkdir(exist_ok=False)
        sub='native-gate/native/P8ScientificTrainCal/'
        for pair,pins in zip(proof['pairs'],P['archives'],strict=True):
            span=pair['span']
            ref=pair['full_diagnostic']
            need(support.ref(ref['path'])==ref and pair['contrast_status']=='diagnostic_only','paired_evidence')
            data=support.read(ref['path'])
            common=set()
            teacher=set()
            rows=[]
            for role,(name,pointer,_),series,run in zip(('frozen','plastic'),pins,data['observations'],pair['runs'],strict=True):
                need(name==run['attempt'] and run['actors']['native']['execution']=='timeout','same_attempt')
                a=diagnostic.SealedWindows(D,name,pointer,support)
                cfg=diagnostic.read_json(a.raw('inputs/runtime-case.json'))['training_binding']
                target,=cfg['receiver_targets']
                rule=cfg['physical_and_algorithm_parameters']['rule']
                need(cfg['method']=='teacher_'+role and cfg['frequency_hz']==20000 and
                     cfg['span_ms']==span and target['teacher_enabled'] and
                     rule==dict(trace_time_constant_s=.02,learning_rate_s=.005,desired_lead_s=.001,
                                declared_feedback_latency_s=.002),'declared_rule')
                start=math.ceil(target['teacher_first_isi_s']*20000)
                B=start+40
                teacher.add(B)
                for i in P['indices']:
                    item,=[q for q in series if q['index']==i]
                    stem='train'+str(i)
                    e=diagnostic.expand(a.raw(sub+stem+'.json.zlib'))
                    need(item['state']=='read' and item['purpose']==e['purpose']=='LocalPlasticity' and
                         item['observed']['terminal_counts']==[4]*4,'matched_window')
                    for key,suffix in [('dense','.csv.qcf'),('feedback','-feedback.csv.qcf')]:
                        a.frame(sub,e['traces'][key],stem+suffix)
                    obs=read_feedback_window(a.root/sub,e['traces'],['R01'],'R01',mode='physical_teacher',
                         teacher_events=dict(rising=[start],falling=[start+20]),rules=[rule]*4,
                         event_journal=None,plastic_phase=True,feedback_delay_ticks=40,
                         allow_unrecorded_terminal_events=True)
                    paths=[]
                    for j,(d,ticks,inc) in enumerate(zip(item['delay_grid_ticks'],item['observed']['terminal_ticks'],
                                                            obs['increments_s'],strict=True)):
                        common.add(tuple(t-d for t in ticks))
                        xs=[(B-t)/400 for t in ticks]
                        terms=[100*(x-.15)*math.exp(-abs(x)) for x in xs]
                        total=math.fsum(terms)
                        error=abs(total-20000*inc)
                        need(error<=1e-6,'edge_sum_vs_measured_recurrence')
                        paths.append(dict(delay=d,arrivals=ticks,contributions=terms,total=total,error_ticks=error,
                                          adjustable=j<3 and role=='plastic'))
                    rows.append(dict(role=role,index=i,paths=paths,origin=start,delivered=B,
                                     spread_ticks=item['spread_ticks'],measured_events=obs['local_events']))
                a.verify_after()
            need(len(rows)==8 and len(teacher)==1 and support.ref(ref['path'])==ref,'matched_design')
            v['summaries'].append(dict(span=span,delivery=B,distinct_shift_corrected_packets=len(common),
                packets=sorted(common),max_error_ticks=max(p['error_ticks'] for r in rows for p in r['paths']),
                detail=support.save(out/f'span{span}.json',rows),
                plastic=[dict(index=r['index'],delays=[p['delay'] for p in r['paths']],
                              increments=[p['total'] for p in r['paths']]) for r in rows if r['role']=='plastic']))
        ctx.declaration()
        v.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
                 actual_delay_edits_attested=False,convergence_assessed=False)
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
