"""D407/A333. Equivalent representations of fixed learned models on 58 inputs."""
import json
from pathlib import Path
import subprocess
import sys
from .common_temporal_allocation import training_controls, middle_controls
from .packet_family_study import require, read, sealed, sha


def run(base, task, exe):
    first=task=='C17'
    a='A-joint' if first else 'A-coupled'
    m='D-half' if first else 'D-transfer'
    sub='D403/C17' if first else 'D400/C28'
    ca=base/('C17R' if first else 'C28')
    cd=base/sub
    _,panel,_=sealed(cd)
    require(sealed(cd)==sealed(ca),'unequal panels')
    target=panel.target.ticks
    middle,=middle_controls(target)
    t,x,y,z=middle.ticks
    data=[target]+[w.ticks for w in training_controls(target)]
    data.extend(p.ticks for p in panel.calibration if p.ticks!=target)
    data.extend(p.ticks for p in panel.test if p.ticks!=target)
    data.extend([middle.ticks,(t,x-1,y-1,z)])
    require(len(data)==len(set(data))==58,'panels')
    def model(f):
        fit=read(f/'training.json')
        require(not fit['error'] and fit['windows']==51,'not admitted')
        return json.loads(fit['model'])
    d=model(cd/m)
    ax=model(ca/a)
    q=d['request']
    r=ax['request']
    units,rem=divmod(q['resistance'],86000000)
    require(not rem and units==(8 if first else 4) and r['synapse_ohms']==4*[86000000],'nominal')
    require(list(target)==q['ticks']==r['center'],'target')
    dh=[q[k] for k in ('site','length','direction','moved')]+[units,d['threshold']]
    ah=r['unit_links']+[r['gain'],r['turn_on'],ax['threshold']]
    lines=''.join(' '.join(map(str,row))+'\n' for row in [dh,ah,*data])
    raw=subprocess.check_output([exe],input=lines,text=True,timeout=240)
    out={}
    for p,line in zip(data,raw.splitlines(),strict=True):
        e,u,v,f,w,h,n=line.split()
        out[p]=dict(D=[float(e),int(u),float(v)],A=[float(f),int(w),float(h)],n=int(n))
    count=0
    def verify(t,side):
        nonlocal count
        p=tuple(t['ticks'])
        _,tick,peak=out[p][side]
        require(tick==(t['spikes'] or [-1])[0],'first crossing')
        if not t['spikes']:
            require(abs(peak-t['peak'])<1e-10,'silent peak')
        count+=1
    for folder,side in [(cd/m,'D'),(ca/a,'A')]:
        table=read(folder/'result.json')
        require(table['complete'] and table['cold_equal'] and len(table['classified'])==33,'test')
        for t in table['classified']:verify(t,side)
    s=read(base/'D403/summary.json')
    shifts=read(base/'D403/shift.json')
    v=s['result'] if first else read(base/'D400/summary.json')['C28']['result']
    verify(v['guard'],'D')
    verify(shifts[sub][m],'D')
    verify(s['axon']['A-middle'] if first else read(ca/'summary.json')['results'][a]['guard'],'A')
    verify(read(base/'C26/development/adjacent/results.json')['C17'][a] if first else shifts['C28'][a],'A')
    require(count==70,'recorded inputs')
    n=sum(v['n'] for v in out.values())
    links=sum(r['unit_links'])+4*40
    return dict(records=count,inputs=len(out),samples=n,contacts=units*3,sites=5,links=links,
                loads_before=n*units*3,loads_after=n*5,unit_event_updates=links*4*len(out),
                delay_event_updates=4*4*len(out),d_model=sha(cd/m/'training.json'),
                a_model=sha(ca/a/'training.json'),header=[dh,ah],
                errors={i:max(v[i][0] for v in out.values()) for i in ('D','A')},
                rows=[dict(ticks=p,**q) for p,q in out.items()])


if __name__=='__main__':
    base,exe=map(Path,sys.argv[1:])
    print(json.dumps({k:run(base,k,exe) for k in ['C17','C28']},allow_nan=False,indent=2,sort_keys=True))
