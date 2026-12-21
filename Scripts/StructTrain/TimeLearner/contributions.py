"""Separate changes in two electrical parameters and repeats of axonal inputs."""
from pathlib import Path
import json
import subprocess
import sys
from .packet_family_study import require, read, sha, digest, sealed
from .common_temporal_allocation import training_controls, middle_controls


def dendrite(base,tmp,name,check=True):
    p=base/name
    names=['D-RC','D-full']
    a,b=[json.loads(read(p/k/'training.json')['model']) for k in names]
    x,y=a['request'],b['request']
    require({k for k in set(x)|set(y) if x.get(k)!=y.get(k)}=={'threshold','shared_resistance','distal_scale'}
            and x.get('middle_contacts',2)==2 and 'tip' not in x,'unmatched inputs')
    lines=[[x['site'],x['length'],x['resistance'],x['middle_scale']]]
    for z in (a,b):
        q=z['request']
        lines.append([q['shared_resistance'],q['distal_scale'],z['threshold']])
    j=read(p/'D-RC/D-RC-train.json')
    require(j['train'] and j['target']==x['ticks'] and not j['inputs'] and not j['model'],'fit')
    raw=''.join(' '.join(map(str,row))+'\n' for row in [*lines,j['target'],*j['calibration']])
    result=subprocess.check_output([tmp/'separate_rc'],input=raw,text=True,timeout=240)
    out={}
    for i,line in enumerate(result.splitlines()):
        num,*words=line.split()
        require(int(num)==i,'sequence')
        z=dict(zip(words[::2],map(float,words[1::2]),strict=True))
        out[['base','R','both','C'][i]]=z
        if not check or i in (1,3):continue
        m=names[i//2]
        guard=read(p/'summary.json')['results'][m]['guard']
        if name=='C28':
            early=read(base/'D403/shift.json')[name][m]
            wide=read(base/'D409/summary.json')[name][m]
        else:
            r=read(base/('D418' if name=='C29' else 'D428')/'summary.json')
            early,wide=r['early'][m],r['wide'][m]
        require(abs(z['level']-[a,b][i//2]['threshold'])<1e-12,'level')
        g,=middle_controls(tuple(j['target']))
        _,u,v,_=g.ticks
        for key,row,ticks,gap in [('guard',guard,list(g.ticks),'gap'),('early',early,[20,u-1,v-1,520],'early_gap'),
                                  ('wide',wide,[20,u-1,v+1,520],'wide_gap')]:
            require(ticks==row['ticks'] and (row['spikes'] or [-1])[0]==z[key],'first spike or inputs')
            if not row['spikes']:require(abs(z['target']-z[gap]-row['peak'])<1e-10,'silent peak')
    require(len(out)==4,'substitutions')
    return out


def axon(base,tmp,name,entry):
    p=base/entry['source']
    c,d,_=sealed(p.parent)
    a=read(p/'training.json')
    model=json.loads(a['model'])
    r=read(p/'result.json')
    require(entry['record']==sha(p/'result.json') and a['proof']['graph']==r['graph']==entry['graph']
            and r['complete'] and r['cold_equal'] and entry['threshold']==model['threshold']
            and r['admission']==digest(a['proof']) and r['protocol']==c['design'],'model')
    x=model['request']
    require(x['synapse_ohms']==[86000000]*4 and x['gain']==2.1598832842500046
            and x['turn_on']==.019279869369902336,'nominal')
    tr=[d.target,*training_controls(d.target.ticks),*d.calibration[1:]]
    panel=tr+list(d.test)
    params=x['unit_links']+[x['gain'],x['turn_on'],model['threshold']]
    text=''.join(' '.join(map(str,row))+'\n' for row in [params,*[s.ticks for s in panel]])
    values=subprocess.check_output([tmp/'replay_c18_axon'],input=text,text=True,timeout=240)
    def parse(line):
        i,y,*t=line.split()
        return int(i),float(y),tuple(map(int,t[:4]))
    rows=list(map(parse,values.splitlines()))
    known=set(a[2] for a in rows[:len(tr)])
    all_peaks=[]
    novel={}
    original=[]
    for z,t,(first,y,key) in zip(r['classified'],d.test,rows[len(tr):],strict=True):
        require((z['spikes'] or [-1])[0]==first and list(t.ticks)==z['ticks'],'decision')
        if not z['spikes']:require(abs(y-z['peak'])<1e-10,'silent peak')
        if t==d.target:
            require(first>=520 and key==rows[0][2] and abs(y-model['late_max'])<1e-10,'target')
            continue
        all_peaks.append(y)
        if first>=0:original.append(z['ticks'])
        if key not in known:novel[key]=(y,first)
    require(len(all_peaks)==32 and novel and len(original)==r['false_positives'],'panel')
    level=model['threshold']
    low=level-max(all_peaks)
    reduced=level-max(y for y,_ in novel.values())
    require(reduced>=low,'impossible decrease')
    return dict(source=entry['source'],count=len(novel),margin=low,new_margin=reduced,
                errors=original,new_errors=sum(i>=0 for y,i in novel.values()),threshold=level)


def study(base,tmp):
    known=read(base/'D429/summary.json')['known']
    primary=read(base/'D431/summary.json')['tasks']
    require(set(primary)==set(known),'sets')
    out={}
    for k,item in known.items():
        if not item['coupled']:continue
        v=axon(base,tmp,k,item['coupled'])
        if item['A-S']:
            require(v['count']==primary[k]['axon']['new'],'same nominal transmission')
        out[k]=v
    return dict(D={k:dendrite(base,tmp,k) for k in ['C28','C29','C31']},A=out,
                C16=axon(base,tmp,'C16',known['C16']['A-S']))


if __name__=='__main__':
    print(json.dumps(study(*map(Path,sys.argv[1:])),allow_nan=False,indent=2,sort_keys=True))
