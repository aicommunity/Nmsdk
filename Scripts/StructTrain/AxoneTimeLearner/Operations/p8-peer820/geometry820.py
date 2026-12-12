"""Bound synchronous edge geometry using sealed Train evidence only."""
import math, csv, hashlib, json, sys, traceback
from pathlib import Path
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer820-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
need(P['kind']=='axone_P8_geometry820' and P['node']=='AQUA3060' and
     P['limits']==dict(memory_bytes=1073741824,maximum_processes=16,maximum_wall_seconds=600) and
     not P['Native_allowed'] and not P['compiler_allowed'] and P['spans']==[25,50,100,200,480] and
     all(P[k] is False for k in ('learning_allowed','receiver_allowed','Test_allowed')),'Train_only')
ctx=support.PeerControl(820,Path(__file__),P,source_files=4)
SRC=support.C.parent/'nmsdk-axone-sdks/p8-local810-01'


def checked(path,digest):
    raw=Path(path).read_bytes()
    need(hashlib.sha256(raw).hexdigest()==digest,'sha256_'+str(path))
    return json.loads(raw)


def shifted(waves,n):
    need(all(0<=a+n<b+n<=30000 for a,b in waves),'window_bound')
    return [[a+n,b+n] for a,b in waves]


def offsets(row,mode):
    d=row[mode]
    waves=d['terminal_intervals']
    delays=row['delays']
    need(len(waves)==len(delays)==4 and delays[3]==[40,40] and all(x[1]==40 for x in delays),
         'fixed_second_delay_and_reference')
    aligned=[shifted(v,40-delay[0]) for v,delay in zip(waves,delays)]
    need(all(v==aligned[0] for v in aligned),'whole_packet_shift')
    return aligned[0]


def solve(waves):
    need(len(waves)==4,'exact_four')
    anchor=waves[3][0]
    ticks=[40+anchor-a for a,b in waves]
    need(all(1<=n<=12000 for n in ticks) and ticks[3]==40,'bounds')
    projected=[shifted(waves,n-40) for n in ticks]
    need(all(v[i][0]==anchor for i,v in enumerate(projected)),'coincidence')
    need(all(v[i][0]!=anchor for i,v in enumerate([shifted(waves,n-39) for n in ticks[:3]])),
         'one_tick_perturbation')
    seconds=[]
    for n in ticks:
        t=n/20000
        raw=int(t*20000)
        if raw<n:t=math.nextafter(t,math.inf)
        need(int(t*20000)==n,'binary64_grid')
        seconds.append(dict(naive_tick=raw,representable_s=t))
    return dict(first_delay_ticks=ticks,coincidence_tick=anchor,latest_fall=max(v[-1][1] for v in projected),
                reference_widths=[b-a for a,b in waves],seconds_check=seconds)


def compare(proof):
    data=checked(proof['reading']['path'],P['reading_sha256'])
    need(data['complete'] and data['offline_counterfactual'] and not data['Native_executed'] and
         data['samples_per_condition']==30001 and len(data['conditions'])==9,'scope')
    src=SRC/'Libraries/Nmsdk-PulseLib/Core/NAxoneDelay.cpp'
    b=src.read_bytes()
    need(hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==P['delay_blob'],'delay_source')
    results=[]
    for span in P['spans']:
        group=sorted([r for r in data['conditions'] if r['span_ms']==span],key=lambda r:r['window'])
        need([r['window'] for r in group]==([0] if span==50 else [0,13]),'historical_windows')
        first=group[0]
        need(first['delays']==[[40,40]]*4 and len(first['source'])==4,'initial')
        for row in group:
            need(row['all_four_terminals_exact'] and row['source']==first['source'] and
                 row['attempt']==first['attempt'] and row['local']['four_at_every_segment'],'known_record')
            for mode in ('baseline','local'):
                need(offsets(row,mode)==offsets(first,mode),'transfer_between_recorded_grids')
        local=solve(offsets(first,'local'))
        stock=offsets(first,'baseline')
        result=dict(span_ms=span,local=local,source=first['source'],attempt=first['attempt'],
                    local_equal_grid=offsets(first,'local'),stock_equal_grid=stock,
                    transferred_between_grids=len(group)==2,stock=None,observed_stock_delay=None,
                    local_minus_observed=None,spread_at_original_final=None)
        if span==50:
            need(len(stock)==5,'negative_input')
            try:solve(stock)
            except ValueError as exc:need('exact_four' in str(exc),'wrong_failure')
            else:raise ValueError('invalid_packet_accepted')
        else:
            final=group[-1]
            old=[pair[0] for pair in final['delays']]
            fronts=[x[i][0] for i,x in enumerate(final['local']['terminal_intervals'])]
            correction=[fronts[-1]-v for v in fronts]
            need([a+b for a,b in zip(old,correction)]==local['first_delay_ticks'],'independent_inverse')
            result.update(stock=solve(stock),observed_stock_delay=old,local_minus_observed=correction,
                          spread_at_original_final=max(fronts)-min(fronts))
        results.append(result)
    need(support.ref(proof['reading']['path'])==proof['reading'],'stable_reading')
    output=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-geometry820-01')
    output.mkdir(exist_ok=False)
    report=support.save(output/'geometry.json',dict(cases=results,scope='Train_only_conditional_edge_geometry',
        learning_performed=False,receiver_included=False,source_sha256=P['reading_sha256']))
    with (output/'geometry.csv').open('x',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['span_ms','path','reference_tick','observed_stock_delay_ticks','conditional_local_delay_ticks',
                         'difference_ticks','direct_binary64_ticks','representable_s'])
        for r in results:
            for j in range(4):
                t=r['local'];s=t['seconds_check'][j]
                writer.writerow([r['span_ms'],j+1,t['coincidence_tick'],(r['observed_stock_delay'] or [None]*4)[j],
                    t['first_delay_ticks'][j],(r['local_minus_observed'] or [None]*4)[j],s['naive_tick'],s['representable_s']])
    return dict(report=report,table=support.ref(output/'geometry.csv'),Train_only=True,learning_performed=False,
                receiver_response_measured=False,spans_checked=len(results),grids_checked=len(data['conditions']))


def worker():
    v=dict(complete=False,Native_executed=False,compiler_executed=False,scientific_admission=False)
    try:
        own,_=ctx.declaration()
        origin=support.C/'p8-peer797-aqua3060-01'
        prefix='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-treecheck797-closed/'
        for name in ('verification.json','owner.json'):
            need((origin/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],prefix+name),'receipt797')
        proof=support.read(origin/'verification.json')
        need(support.natural(support.read(origin/'owner.json')) and proof['complete'] and
             proof['reading']['sha256']==P['reading_sha256'] and proof['closed_loop_baseline_verified'],'qualified797')
        v.update(compare(proof))
        ctx.declaration()
        v.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'])
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
