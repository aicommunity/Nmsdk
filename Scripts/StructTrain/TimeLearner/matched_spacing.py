"""D448 and A375. Matched spacing. Inputs restricted to targets and training contrasts."""
from pathlib import Path
import json
import subprocess
import sys
from .common_temporal_allocation import training_controls
from .packet_family_study import require,read,sha


def run(cmd,rows):
    raw=''.join(' '.join(map(str,row))+'\n' for row in rows)
    return subprocess.check_output([cmd],input=raw,text=True,timeout=240).splitlines()


def dendrite(base,tmp,k):
    folder=(base/'D444' if k=='C33' else base)/k/'D-eighths'
    f=folder/'training.json'
    t=read(f)
    ev=t['evidence']
    r=ev['request']
    job=read(folder/'D-eighths-train.json')
    target=job['target']
    require(job['train'] and not job['model'] and not job['inputs'] and r['ticks']==target
            and r['resistance']==688000000,'training')
    panel=[target,*[list(t.ticks) for t in training_controls(target)]]
    def measure(tip,mid):
        # share_pair uses quarters. Mode 21 reports eighths.
        header=[r['site'],r['length'],tip/2,mid/2]
        data=run(tmp/'share_pair',[header,*panel])
        require(len(data)==8,'rows')
        ticks=[int(row.split()[0]) for row in data]
        peaks=[float(row.split()[1]) for row in data]
        early=float(data[0].split()[2])
        low=[early,*peaks[1:]]
        i=low.index(max(low))
        return dict(tip=tip,middle=mid,ticks=ticks,peaks=peaks,lower=low[i],upper=peaks[0],
                    limiter=i,gap=peaks[0]-low[i])
    initial=measure(0,0)
    actual=measure(r['tip_eighths'],r['middle_eighths'])
    fractional=measure(ev['tip_estimate'],ev['middle_estimate'])
    s=ev['stability']
    require(abs(initial['gap']-s['initial_high']+s['initial_low'])<1e-12 and
            abs(actual['lower']-s['low'])<1e-12 and abs(actual['upper']-s['high'])<1e-12
            and actual['limiter']==s['limiter'],'check calculation')
    if k=='C33':
        previous=read(base/'D442/summary.json')['D'][k]['fractional']
        require(max(abs(x-y) for x,y in zip(previous['peaks'],fractional['peaks'],strict=True))<1e-12
                and t['proof']['lower']==s['low'] and abs(actual['upper']-t['proof']['upper'])<1e-10,
                'D442 and D444')
    else:
        require(t['error']=='packet_training_gap' and t['windows']==2 and
                t['pair']['control']==panel[actual['limiter']] and
                abs(actual['upper']-t['pair']['high'])<1e-10 and
                abs(actual['lower']-t['pair']['low'])<1e-10,'two native observations')
    return dict(training=sha(f),target=target,panel=panel,site=r['site'],length=r['length'],
                initial=initial,actual=actual,fractional=fractional)


def axon(base,tmp,d,native=True):
    names=['C33','C34']
    c=[2.1598832842500046,.019279869369902336]
    targets=[d[k]['target'] for k in names]
    raw=run(tmp/'stem_state',[c,*targets])
    require(len(raw)==6,'histories')
    rows={}
    for i,k in enumerate(names):
        t=targets[i]
        rows[k]={}
        for j,key in enumerate(['original','rest','swapped']):
            line=raw[3*i+j].split()
            rise=list(map(int,line[:4]))
            fall=list(map(int,line[4:8]))
            rows[k][key]=dict(rise=rise,fall=fall,initial=list(map(float,line[8:])),
                        lags=[rise[u]-t[u] for u in (1,2)],links=[40+rise[3]-r for r in rise])
        if native:
            f=base/k/'A-policy/training.json'
            ev=read(f)['evidence']
            q=ev['request']
            orig=rows[k]['original']
            # PacketController::recordEdges stores only rising transitions.
            # Row 2 belongs to the output of the next active segment.
            edges=ev['first_edges']
            require([q['gain'],q['turn_on']]==c and q['center']==t and
                    edges[:2]==[orig['rise'],orig['rise']],'native stem onsets')
            require(edges[3:]==[[v+40+n for v in orig['rise']] for n in q['unit_links']],
                    'native arrival onsets')
            rows[k].update(training=sha(f),links=q['unit_links'])
    a,b=rows.values()
    return dict(rows=rows,rest_equal=a['rest']['lags']==b['rest']['lags'],
                swap_equal=all(u['original']['lags']==v['swapped']['lags'] and
                u['original']['initial']==v['swapped']['initial'] for u,v in [(a,b),(b,a)]))


def compare(base,tmp):
    d={k:dendrite(base,tmp,k) for k in ('C33','C34')}
    require([b-a for a,b in zip(d['C33']['target'],d['C34']['target'])]==[0,39,39,0],'contrast')
    return dict(D=d,A=axon(base,tmp,d))


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,indent=2,sort_keys=True))
