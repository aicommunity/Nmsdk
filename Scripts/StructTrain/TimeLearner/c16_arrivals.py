"""A316. Check how a shorter second path changes the order of the maxima."""
from pathlib import Path
import json
import subprocess
import sys
from .packet_family_study import require, read, sealed, digest


def measure_paths(root,tmp):
    old=root.parent/'C16'
    ref=root.parent/'C16R'
    c,d,h=sealed(old)
    require((c,d,h)==sealed(ref)==sealed(root),'changed panel')
    target=list(d.target.ticks)
    foil=[20,108,246,520]
    extra=[20,225,265,520]
    require([x['ticks'] for x in read(old/'A-S/result.json')['classified']
             if x['spikes'] and x['ticks']!=target]==[foil],'reference error')
    estimates={}
    for task,m in [(old,'A-S'),(ref,'A-sync')]:
        folder=task/m
        fit=read(folder/'training.json')
        result=read(folder/'result.json')
        model=json.loads(fit['model'])
        t=model['request']
        require(result['admission']==digest(fit['proof']) and result['protocol']==c['design']
                and t['synapse_ohms']==[86000000]*4,'wrong record')
        if m=='A-S':
            prev=t
        else:
            require(all(prev[k]==t[k] for k in ('center','gain','turn_on','synapse_ohms'))
                    and prev['unit_links']==[540,445,312,40] and t['unit_links']==[540,444,312,40],
                    'unexpected change')
        params=t['unit_links']+[t['gain'],t['turn_on'],model['threshold']]
        data=''.join(' '.join(map(str,row))+'\n' for row in [params,target,foil,extra])
        raw=subprocess.check_output([tmp/'replay_c18_axon'],input=data,text=True,timeout=240)
        table=[]
        for ticks,line in zip([target,foil,extra],raw.splitlines(),strict=True):
            tick,peak,*fronts=line.split()
            arrivals=[int(i)+delay for i,delay in zip(fronts[:4],t['unit_links'],strict=True)]
            if ticks!=extra:
                row,=[r for r in result['classified'] if r['ticks']==ticks]
                require(int(tick)==(row['spikes'] or [-1])[0],'changed crossing')
                if not row['spikes']:require(abs(float(peak)-row['peak'])<1e-10,'silent peak')
            table.append(dict(ticks=ticks,path_end=arrivals,
                              synapse_onsets=[i+40 for i in arrivals],peak=float(peak),first=int(tick)))
        require(abs(table[0]['peak']-model['late_max'])<1e-10,'target peak')
        estimates[m]=dict(level=model['threshold'],table=table,
                          difference=table[0]['peak']-table[1]['peak'])
    for a,b in estimates.items():
        b['crossings']={name:[x['peak']>=z['level'] for x in b['table']] for name,z in estimates.items()}
    return estimates


if __name__=='__main__':
    print(json.dumps(measure_paths(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
