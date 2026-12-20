"""C25. Compare native signals and fixed controls. No test-based fitting."""
from pathlib import Path
import json
import subprocess
import sys
from .compare_c16 import windows
from .common_temporal_allocation import middle_controls
from .packet_family_study import require, read, sealed


def compare(root,tmp):
    # D360. The three models were trained separately; do not pool their scores.
    checks={}
    for m in ['D-first','D-scale']:
        diffs={}
        for phase,n in zip(['train','part0','part1','part2','cold'],[51,11,11,11,1]):
            l=windows(root/'D-S'/('D-S-'+phase))
            r=windows(root/m/(m+'-'+phase))
            diff=[a!=b for a,b in zip(l,r,strict=True)]
            require(len(diff)==n,'wrong trace count')
            diffs[phase]=sum(diff)
        checks[m]=diffs
    # D362. Assess the already prescribed middle-pair safeguard on open
    # training solutions. Keep rejected cases and unaffected cases visible.
    f=root.parent/'C24/development'
    limits=read(f/'limits.json')
    bounds={}
    for row in (f/'open.in').read_text().splitlines():
        task,*cols=row.split()
        ticks=list(map(int,cols))
        v=limits[task]
        panel=middle_controls(ticks)
        if not v.get('admitted'):
            bounds[task]=dict(status=v['reason'])
            continue
        if not panel:
            bounds[task]=dict(status='no probe')
            continue
        a=v['settings']
        # One required input. The replay utility accepts batches of 33.
        t=' '.join(map(str,panel[0].ticks))+'\n'
        text=' '.join([a[0],str(v['threshold']),*a[1:]])+'\n'+t*33
        raw=subprocess.check_output([tmp/'packet_baselines','test'],input=text,text=True,timeout=240)
        i,x=raw.splitlines()[0].split()
        bounds[task]=dict(status='checked',ticks=panel[0].ticks,contacts=int(a[4]),
                          crossing=int(i),gap=v['high']-float(x),threshold_margin=v['threshold']-float(x))
    require(len(bounds)==len(limits),'incomplete coverage')
    # A294. The physical and numerical paths differ at a single site.
    r=read(root/'A-route/training.json')
    base=r['evidence']['request']
    full=json.loads(read(root/'A-full/training.json')['model'])['request']
    require(base['gain']==full['gain'] and base['turn_on']==full['turn_on'] and
            base['synapse_ohms']==[86000000]*4,'different stem or synapse')
    delta=[a-b for a,b in zip(full['delays'],base['unit_links'],strict=True)]
    require(delta==[0,0,1,0] and r['pair']['control']==[20,296,467,520],'path difference')
    return dict(different_windows=checks,middle_bounds=bounds,delay_change=delta)


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
