"""What changed on the two known C14R errors of the basic RC model?"""
from pathlib import Path
import json
import sys
from .compare_first import checked_manifest
from .compare_c16 import windows
from .packet_project_reader import ROW
from .packet_family_study import require, read, sha


def peaks(folder,method,archive=None):
    f=folder/method
    verified=checked_manifest(archive) if archive else None

    def checked(p):
        if verified is not None:
            require(sha(p)==verified[p.relative_to(archive).as_posix()],'S25 comparison source')
        return read(p)

    model=json.loads(checked(f/'training.json')['model'])
    r=checked(f/'result.json')
    target=model['request']['ticks']
    series=next(windows(f/(method+'-train')))
    top=max(v[3] for tick,v in enumerate(ROW.iter_unpack(series)) if tick>=520)
    require(top==model['late_max'],'late maximum')
    points=[]
    for phase in ('part0','part1','part2'):
        run=f/(method+'-'+phase)
        inputs=checked(run.with_suffix('.json'))['inputs']
        if verified is not None:
            meta,=checked(run/'usage.json')['raw']
            raw=run/'raw'/(meta['name']+'.gz')
            require(sha(raw)==verified[raw.relative_to(archive).as_posix()],'reference voltages')
        for ticks,w in zip(inputs,windows(run),strict=True):
            z=r['classified'][len(points)]
            require(ticks==z['ticks'],'input')
            first=next((k for k,t in enumerate(ROW.iter_unpack(w)) if t[3]>=model['threshold']),-1)
            require(first==(z['spikes'] or [-1])[0],'onset')
            peak=max(t[3] for k,t in enumerate(ROW.iter_unpack(w)) if first<0 or k<=first)
            points.append(dict(ticks=ticks,first=first,peak_through_first=peak,minus_target=peak-top))
    require(len(points)==33,'test')
    return target,points,model


def compare(base):
    old,a,left=peaks(base/'S25/C14R','D-RC',base/'S25')
    new,b,right=peaks(base/'D349/C14R','D-first')
    require(old==new and [v['ticks'] for v in a]==[v['ticks'] for v in b],'different panels')
    rows=[dict(rc=u,first=v) for u,v in zip(a,b) if u['ticks']!=old and u['first']>=0]
    require(len(rows)==2,'known errors')
    changed={k:[left['request'].get(k),right['request'].get(k)]
             for k in sorted(left['request'].keys()|right['request'].keys())
             if k!='threshold' and left['request'].get(k)!=right['request'].get(k)}
    return dict(differences=changed,errors=rows,targets=[left['late_max'],right['late_max']],
                thresholds=[left['threshold'],right['threshold']])


if __name__=='__main__':
    print(json.dumps(compare(Path(sys.argv[1])),indent=2,sort_keys=True,allow_nan=False))
