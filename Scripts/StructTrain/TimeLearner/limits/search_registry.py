"""Reconstruct prior isolated examples from the sealed series and open physical probes."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.cycle_allocate import prior,guard,read,sha,write,require
from TimeLearner.limits.independent import fixed,identity


def registry(previous,series,exposure):
    old,centres=prior(previous)
    lock=read(series/'lock.json')
    require(lock['old']==sha(previous/'lock.json'),'earlier list')
    for i in range(1,17):
        key=f'sealed/G{i:02}.json'
        require(lock['files'][key]==sha(series/key),'series G register')
        s,h=read(series/key)
        old.update(guard(s,h,old,centres))
        centres.add(tuple(s['target']))
    extra=set()
    def register(t):
        if isinstance(t,(list,tuple)) and len(t)==4 and t[-1]-t[0]==500:
            extra.add(fixed(identity(t)))
    logs={}
    for f in sorted(exposure.glob('teacher/*-query/choice.json')):
        q=read(f)
        for t in q['pool']:
            register(t)
        logs[f.parent.name]=sha(f)
    require(len(logs)==13,'incomplete teacher inventory')
    roots=[series.parent/('n'+str(n))/'grid' for n in (4,11,12,17)]
    roots+=[exposure/k for k in ('r30/probes','teacher/probes','structural/probes','arbor/probes',
             'cables/probes','parameter','diagnosis','calibration','panel','maps','approx')]
    count=0
    for root in roots:
        for path in root.glob('**/result.json'):
            info=read(path)
            if isinstance(info,dict):
                if 'input' in info and isinstance(info['input'],dict):
                    register(info['input'].get('ticks'))
                register(info.get('ticks'))
                count+=1
    for p in (exposure/'teacher').glob('*/job.json'):
        for row in read(p)['calibration']['rows']:
            register(row['ticks'])
    require(count>100,'incomplete probes')
    return dict(previous=sha(previous/'lock.json'),series=sha(series/'lock.json'),
                centers=sorted(centres),registered=sorted(old),additional=sorted(extra-old),
                queries=logs,probe_files=count)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('previous',type=Path)
    p.add_argument('series',type=Path)
    p.add_argument('exposure',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    d=registry(a.previous,a.series,a.exposure)
    write(a.output,d)
    print(*(len(d[k]) for k in ['registered','centers','additional','queries']),d['probe_files'])
