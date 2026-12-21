"""Study on existing targets only. Read no test inputs or results."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
from .common_temporal_allocation import middle_controls
from .packet_family_study import require, read, sha


def run(base,exe):
    old=read(base/'C16R2/coverage.json')
    require(set(old)=={'S25-N',*['C'+str(i) for i in range(16,28)]},'tasks')
    def one(name):
        p=base/('S25/S25-N' if name=='S25-N' else name)
        x=read(p/'D-full/D-full-train.json')
        y=read(p/'A-S/A-S-train.json')
        require(x['target']==y['target'] and x['calibration']==y['calibration'] and
                len(x['calibration'])==16 and all(not j['inputs'] and j['train']
                and not j['model'] for j in [x,y]),'not training')
        t=x['target']
        probe=middle_controls(t)
        a,d=old[name]['A'],old[name]['D']
        paths=a.get('settings',[0]*4)
        require(len(paths)==4 and all(int(v)==v for v in paths),'lengths')
        feed=[t,*x['calibration'],[len(probe)],*[u.ticks for u in probe],
              list(map(int,paths)),[a.get('threshold',-1)]]
        raw=''.join(' '.join(map(str,row))+'\n' for row in feed)
        ax,br=subprocess.check_output([exe],text=True,input=raw,timeout=240).splitlines()
        k,s,*rest=ax.split()
        require(k=='A' and (s=='-')==(not probe or 'error' in a),'axon')
        info=dict(status=a.get('error','ok'))
        if s!='-':
            hi,th,goal=map(float,rest)
            require(th==a['threshold'] and goal>th,'fixed axon level')
            info.update(same_fronts=bool(int(s)),peak=hi,threshold=th,guard_response=hi>=th,target=goal)
        k,stage,status,*rest=br.split()
        require(k=='D' and status in ['ok','stop'],'branch')
        r=dict(stage=int(stage),status=status)
        if status=='stop':
            r['reason']=' '.join(rest)
            require(r['reason'] in ('no joint transfer','joint transfer failed','training gap',
                    'calibration gap','empty transfer interval','nonunique transfer',
                    'transfer flat constraint','transfer geometry'),'unexpected '+br)
        else:
            goal,lo,level,v,moved=map(float,rest)
            require(goal>level>lo and (v==-1)==(not probe),'branch level')
            r.update(target=goal,low=lo,threshold=level,moved=int(moved))
            if probe:r.update(peak=v,guard_response=v>=level)
        if d['stage']==9:
            require(r['stage']==9 and r['status']=='ok' and abs(r['threshold']-d['threshold'])<1e-12,
                    'lost structural fit')
        return name,dict(target=t,probe=probe[0].ticks if probe else None,A=info,D=r,
                         source=sha(p/'D-full/D-full-train.json'))
    with ThreadPoolExecutor(max_workers=3) as pool:
        return dict(pool.map(one,sorted(old)))


if __name__=='__main__':
    print(json.dumps(run(*map(Path,sys.argv[1:])),allow_nan=False,indent=2,sort_keys=True))
