"""D437/A364. Compare a repeat using three nominal synapses to the first assignment."""
from pathlib import Path
import json
import sys
from .compare_c16 import windows, ROW
from .compare_c17 import replay
from .compare_c18 import axon
from .compare_packet_families import native
from .compare_packet_restricted import freeze_lines
from .packet_family_study import PHASES,read,sha,require,sealed,observation,digest
from .threshold_tolerance import limits


def compat(base):
    root=base/'D437'
    summary={}
    for m,n in [('A-policy',4),('D-policy',11)]:
        path=root/'compat'/m
        old=base/'C32'/m/(m+'-cold')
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
    folder=base/'C32'
    info={}
    for m in ['A-S','A-RC']:
        p=folder/m
        r=read(p/'training.json')
        require(r['error']=='packet_training_gap' and r['pair']['gap']==0
                and r['pair']['control']==[20,249,294,520],'wrong pair')
        a,b=windows(p/(m+'-train'))
        pairs=list(zip(ROW.iter_unpack(a),ROW.iter_unpack(b),strict=True))
        require(any(x[1]!=y[1] for x,y in pairs),'same input twice')
        info[m]=dict(equal=sum(x[3]==y[3] for x,y in pairs),all=len(pairs))
    p=folder/'A-policy'
    a=read(p/'training.json')
    r=read(p/'result.json')
    model=json.loads(a['model'])
    rows=r['classified']
    require(r['admission']==digest(a['proof']) and r['complete'] and r['cold_equal'],'admission')
    q=dict(request=model['request'],model=model,stem=a['evidence']['first_edges'][0])
    peaks=axon(folder,tmp,'A-policy',q,rows,sealed(folder)[1])
    raw=freeze_lines(folder,'A-policy',q,rows).splitlines()[1:]
    z=q['timing']
    require([list(map(int,x.split()[4:8])) for x in raw]==z['test'],'stem recordings')
    known=z['calibration']+z['controls']
    matches=[]
    novel={}
    for i,(s,row) in enumerate(zip(z['test'],rows,strict=True)):
        if row['kind']=='target':continue
        if s in known:
            matches.append(dict(index=known.index(s),onsets=s,input=row['ticks']))
        else:novel[tuple(s)]=(peaks[i],row)
    require(novel,'no new inputs')
    level=model['threshold']
    info['A-policy']=dict(new_count=len(novel),matched=matches,all_errors=r['false_positives'],
                          new_errors=sum(bool(x['spikes']) for _,x in novel.values()),
                          margin=level-max(v for v,x in zip(peaks,rows,strict=True) if x['kind']!='target'),
                          new_margin=level-max(v for v,_ in novel.values()))
    return info


def compare(base,tmp):
    root=base/'D437'
    plan=read(root/'declaration.json')
    require(plan['protocol']==sha(root/'protocol437.txt') and plan['source']==sha(root/'source.tar')
            and plan['prior']==sha(base/'D436/summary.json')
            and plan['reader']==sha(root/'reader_source/packet_family_study.py'),'provenance')
    m='D-capacity'
    out=dict(compat=compat(base),axon=signals(base,tmp))
    for k in ['C31','C32']:
        p=root/k
        x=read(p/'experiment.json')
        require(sealed(p)==sealed(base/k) and x['methods']==[m] and x['binary']==plan['binary'],'protocol')
        q,rows=native(p,m)
        out[k]=q
        if k=='C31':
            require(q['error']=='packet_close_interval' and q['training_windows']==0 and not rows,'out of range')
            continue
        if q['error']:continue
        forecast=read(base/'D436/summary.json')['D']
        require(abs(q['model']['threshold']-forecast['accepted'])<1e-12,'calibration')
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
            differences=[]
            for old,new in zip(r['classified'],rows,strict=True):
                require(old['ticks']==list(new['ticks']) and old['kind']==new['kind'],'identical panels')
                if old['spikes']!=new['spikes']:differences.append([old['ticks'],old['spikes'],new['spikes']])
            q['comparison'][other]=dict(onsets=r['target']['spikes'],fp=r['false_positives'],
                changes=differences,decisions=sum(bool(b)!=bool(c) for _,b,c in differences))
    return out


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,indent=2,sort_keys=True))
