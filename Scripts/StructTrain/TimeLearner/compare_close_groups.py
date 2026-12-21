"""D444/A371. Compare a repeat using three groups of eight synapses to the first assignment."""
from pathlib import Path
import json
import sys
import subprocess
from .compare_c16 import windows,groups
from .compare_packet_families import native
from .packet_family_study import PHASES,read,sha,require,sealed,observation,digest
from .threshold_tolerance import limits


def compat(base):
    root=base/'D444'
    summary={}
    for m,n in [('A-policy',4),('D-policy',17),('D-capacity',11)]:
        path=root/'compat'/m
        parent={'A-policy':'C33','D-policy':'C32','D-capacity':'D437/C32'}[m]
        old=base/parent/m/(m+'-cold')
        ref=read(old.with_suffix('.json'))
        spec=path.with_suffix('.json')
        require(read(spec)==dict(ref,binary=read(root/'declaration.json')['binary'],node=n),
                'changed cold project')
        rows,model,_,graph=observation(path,spec)
        before,orig,_,g=observation(old,old.with_suffix('.json'))
        a,=windows(path)
        b,=windows(old)
        require(len(rows)==len(before)==1 and model==orig and graph==g and a==b,'model changed')
        summary[m]=dict(equal=True,bytes=len(a),cpu=read(path/'usage.json')['cpu'])
    return summary


def signals(base,tmp):
    folder=base/'C33'
    originals={}
    result={}
    for m in ['A-S','A-RC','A-full','A-policy']:
        f=folder/m
        a=read(f/'training.json')
        r=read(f/'result.json')
        require(not a['error'] and r['complete'] and r['cold_equal'] and
                r['admission']==digest(a['proof']),'admission')
        records=[z for p in ('train',*PHASES) for z in windows(f/(m+'-'+p))]
        require(len(records)==85,'record length')
        if m=='A-S':originals=records
        result[m]=dict(equal=sum(x==y for x,y in zip(originals,records,strict=True)),
                    threshold=a['proof']['threshold'],fp=r['false_positives'],onsets=r['target']['spikes'])
    return result


def replay(root,tmp,m,r,rows):
    q=r['request']
    level=r['model']['threshold']
    b=[q['site'],q['length'],q['tip_eighths'],q['middle_eighths'],level]
    text=''.join(' '.join(map(str,row))+'\n' for row in [b,*[z['ticks'] for z in rows]])
    out=subprocess.check_output([tmp/'eight_contacts'],input=text,text=True,timeout=240)
    require(len(out.splitlines())==len(rows)==33,'test length')
    free=[]
    for z,line in zip(rows,out.splitlines(),strict=True):
        _,peak,_,tick=line.split()
        require(int(tick)==(z['spikes'] or [-1])[0],'first crossing')
        if not z['spikes']:
            require(abs(float(peak)-z['peak'])<1e-10,'silent peak')
        free.append(float(peak))
    pos,=[i for i,z in enumerate(rows) if z['kind']=='target']
    neg=[i for i in range(len(rows)) if i!=pos]
    i=max(neg,key=free.__getitem__)
    require(abs(free[pos]-r['model']['late_max'])<1e-10,'target peak')
    r.update(observed=33,threshold=level,cold=True,onsets=rows[pos]['spikes'],
             latency_ms=[(t-520)/20 for t in rows[pos]['spikes']],
             fp_inputs=[rows[k]['ticks'] for k in neg if rows[k]['spikes']],
             false_by_group=groups(rows),free_negative_input=rows[i]['ticks'],
             free_target=free[pos],free_negative=free[i],threshold_gap=free[pos]-free[i],
             minimum_percent=100*(1-free[i]/level),target_percent=100*(free[pos]/level-1))
    r['fp']=len(r['fp_inputs'])
    r['training_gap']=r['model']['stability']['high']-r['model']['stability']['low']
    return free


def compare(base,tmp):
    root=base/'D444'
    plan=read(root/'declaration.json')
    require(plan['protocol']==sha(root/'protocol444.txt') and plan['source']==sha(root/'source.tar')
            and plan['prior']==sha(base/'D443/summary.json')
            and plan['reader']==sha(root/'reader_source/packet_family_study.py'),'provenance')
    m='D-eighths'
    out=dict(compat=compat(base),axon=signals(base,tmp))
    for k in ['C31','C33']:
        p=root/k
        x=read(p/'experiment.json')
        require(sealed(p)==sealed(base/k) and x['methods']==[m] and x['binary']==plan['binary'],'protocol')
        q,rows=native(p,m)
        out[k]=q
        if k=='C31':
            require(q['error']=='packet_close_interval' and q['training_windows']==0 and not rows,'out of range')
            continue
        if q['error']:continue
        forecast=read(base/'D443/summary.json')['D']
        require(abs(q['model']['threshold']-forecast['threshold'])<1e-12,'calibration')
        replay(p,tmp,m,q,rows)
        a=q['model']
        q['tolerance']=limits(a['late_max'],a['early_max'],q['free_negative'],a['threshold'])
        q['comparison']={}
        f=base/k
        for other in read(f/'experiment.json')['methods']:
            u=read(f/other/'training.json')
            if u['error']:
                require(not (f/other/'result.json').exists(),'failure')
                q['comparison'][other]=dict(error=u['error'])
                continue
            r=read(f/other/'result.json')
            require(r['protocol']==x['design'] and r['admission']==digest(u['proof']) and
                    r['complete'] and r['cold_equal'],'record')
            require(read(p/m/'training.json')['released']>=max(z['start']+z['wall'] for z in r['costs'])-10,'early repeat')
            differences=[]
            for old,new in zip(r['classified'],rows,strict=True):
                require(old['ticks']==list(new['ticks']) and old['kind']==new['kind'],'identical panels')
                if old['spikes']!=new['spikes']:differences.append([old['ticks'],old['spikes'],new['spikes']])
            q['comparison'][other]=dict(onsets=r['target']['spikes'],fp=r['false_positives'],
                changes=differences,decisions=sum(bool(b)!=bool(c) for _,b,c in differences))
    return out


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,indent=2,sort_keys=True))
