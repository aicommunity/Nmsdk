"""Is the measured teacher rule stationary at the desired relative timing?"""
from pathlib import Path
import math,csv,sys,traceback,itertools
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer833-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
need(P['kind']=='axone_P8_alignment833' and P['node']=='AQUA3060' and
     P['scope']=='post_hoc_original_Train_only' and P['spans']==[25,100,200,480] and
     [P[k] for k in ('tau_ticks','rate_ticks','lead_ticks','reference','neighborhood')]==[400,100,60,40,[-1,0,1]]
     and not any(x for k,x in P.items() if k.endswith('_allowed')),'static_scope')
ctx=support.PeerControl(833,Path(__file__),P,source_files=4)
OUT=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-alignment833-01')


def rule(packet,B,d):
    need(1<d<12000 and len(packet)==4 and all(0<a+d<30000 for a in packet),'packet')
    dt=[B-a-d for a in packet]
    weights=[math.exp(-abs(t)/400) for t in dt]
    c=math.fsum(weights)/4
    L=math.fsum(w*t for w,t in zip(weights,dt))/(4*c)
    direct=math.fsum(100*(t/400-.15)*w for t,w in zip(dt,weights))
    need(abs(direct-c*(L-60))<1e-10,'linear_lead')
    return dict(delay=d,slope_magnitude=c,zero_lead=L,signal=direct)


def unavoidable(rows):
    # All |c_i(L_i-L)| <= e iff all three closed intervals intersect.
    e=max(abs(a['zero_lead']-b['zero_lead'])/(1/a['slope_magnitude']+1/b['slope_magnitude'])
          for a,b in itertools.combinations(rows,2))
    def gap(x):
        return max(r['zero_lead']-x/r['slope_magnitude'] for r in rows)-min(
            r['zero_lead']+x/r['slope_magnitude'] for r in rows)
    need(abs(gap(e))<1e-8 and (e==0 or gap(e*.999)>0),'interval_duality')
    return e


def worker():
    v=dict(complete=False,models_executed=False,learning_performed=False,Test_used=False,rows=[])
    try:
        own,_=ctx.declaration()
        evidence={}
        def receipt(tag):
            folder=support.C/f'p8-peer{tag[-3:]}-aqua3060-01'
            base=f'Docs/StructTrain/AxoneTimeLearner/Attempts/p8-{tag}-closed/'
            for name in ('verification.json','owner.json'):
                need((folder/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],base+name),'receipt')
            proof=support.read(folder/'verification.json')
            need(proof['complete'] and support.natural(support.read(folder/'owner.json')),'natural')
            evidence[tag]=support.ref(folder/'verification.json')
            return proof
        g=receipt('geometry820')
        s=receipt('signal831')
        need(g['Train_only'] and not g['learning_performed'] and not s['models_executed'],'Train')
        def read(ref):
            need(support.ref(ref['path'])==ref,'archive_record')
            evidence[Path(ref['path']).name]=ref
            return support.read(ref['path'])
        cases={q['span_ms']:q for q in read(g['report'])['cases']}
        need(len(cases[50]['stock_equal_grid'])==5 and cases[50]['stock'] is None,'no_ordinal_solution_for_five')
        for span,q in zip(P['spans'],s['summaries'],strict=True):
            need(q['span']==span and q['distinct_shift_corrected_packets']==1,'one_shape')
            packet,=q['packets']
            grid=cases[span]
            need(packet==[a-40 for a,b in grid['stock_equal_grid']],'same_stock_fronts')
            B=q['delivery']
            measured=read(q['detail'])
            need(len(measured)==8,'paired_inputs')
            for obs in measured:
                need(obs['delivered']==B and len(obs['paths'])==4,'common_teacher')
                for r in obs['paths']:
                    d=r['delay']
                    need([t+d for t in packet]==r['arrivals'] and
                         abs(rule(packet,B,d)['signal']-r['total'])<1e-9,'recover_all_observed_signals')
            A=packet[3]+40
            exact=[A-x for x in packet]
            old=grid['observed_stock_delay']
            need(exact==grid['stock']['first_delay_ticks'] and old[3]==40 and
                 all(abs(x-y)<=1 for x,y in zip(exact,old)),'reference')
            center=[rule(packet,B,d) for d in exact[:3]]
            managed=[rule(packet,B,d) for d in old[:3]]
            near=[[rule(packet,B,d+offset) for offset in P['neighborhood']] for d in exact[:3]]
            need(unavoidable([center[0]]*3)==0 and len(set(exact))==4,'identical_input_control')
            v['rows'].append(dict(span=span,delivery=B,anchor=A,exact=center,managed=managed,
                any_common_lead_minimax_ticks=unavoidable(center),
                one_tick_any_common_lead_lower_bound=min(unavoidable(triple) for triple in itertools.product(*near)),
                one_tick_original_lead_lower_bound=max(min(abs(r['signal']) for r in group) for group in near)))
        need(all(support.ref(r['path'])==r for r in evidence.values()),'unchanged')
        OUT.mkdir(exist_ok=False)
        with (OUT/'alignment.csv').open('x',encoding='utf-8-sig',newline='') as f:
            writer=csv.writer(f)
            writer.writerow(['span_ms','grid','path','teacher_delivery_ticks','reference_ticks','delay_ticks',
                             'increment_ticks','zero_total_lead_ticks','slope_magnitude'])
            for row in v['rows']:
                for kind in ('exact','managed'):
                    for j,r in enumerate(row[kind],1):
                        writer.writerow([row['span'],kind,j,row['delivery'],row['anchor'],r['delay'],
                                         r['signal'],r['zero_lead'],r['slope_magnitude']])
        ctx.declaration()
        v.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
                 table=support.ref(OUT/'alignment.csv'),sources=evidence,classification_assessed=False)
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
