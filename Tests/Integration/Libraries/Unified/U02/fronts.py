"""Playback audit, limited to the first Iris window and isolated temporal packets."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import csv
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import traceback

work = Path.cwd()
frozen = work.parent / 'frozen'
u01 = work.parents[1] / 'U01'
sys.path.insert(0, str(frozen))
from verify import check, digest, rows, spans

assert not sys.flags.optimize and sys.platform == 'linux'
out = work / sys.argv[1]
out.mkdir()
runtime = out / 'runtime'
runtime.mkdir()
exe = runtime / 'Uni01'
for f in [exe, runtime / 'NeuroModelerConsole.ini']:
    shutil.copy2(u01 / 'runtime/Release' / f.name, f)
assert digest(u01 / 'tools/probe.cpp') == digest(frozen / 'probe.cpp')
assert digest(u01 / 'tools/verify.py') == digest(frozen / 'verify.py')
print('U01', digest(exe), digest(runtime / 'NeuroModelerConsole.ini'))
cases = {}
index = {}

def register(name, samples, hz, ticks, starts=None, gap=0, mode=-1, **extra):
    assert name not in cases
    cases[name] = dict(samples=samples, starts=starts or [0], ticks=ticks, gap=gap,
                       hz=hz, legacy=mode, category='exact' if mode < 0 else 'source', **extra)

def tasks():
    for series in 'GH':
        s = (frozen / 'tasks' / (series+'.txt')).read_text().strip()
        while s:
            record, end = json.JSONDecoder().raw_decode(s)
            assert len(record) == (2 if series=='G' else 3)
            t, h = record[:2]
            s = s[end:].strip()
            if int(t['name'][1:]) <= 16:
                yield t, h

# Batch delivery in independent 1600-tick windows. No classification by this probe.
for t, h in sorted(tasks(), key=lambda pair: pair[0]['name']):
    name = t['name']
    g = t['target']
    panel = [g]
    for r in [10, 30]:
        for dx in [-r,0,r]:
            for dy in [-r,0,r]:
                x,y = g[1]+dx, g[2]+dy
                if (dx or dy) and 60 <= x <= y-40 and y <= 480:
                    panel.append([20,x,y,520])
    if 'order_seed' in t:
        import random
        random.Random(t['order_seed']).shuffle(panel)
    groups = dict(train=panel, calibration=t['cal']['T'], repeat=[g],
                  boundary=h['boundary'], remote=h['remote'], positive=h['positive'])
    events = [e for v in groups.values() for e in v]
    assert all(len(e)==4 and e[0]==20 and e[-1]==520 and
               min(b-a for a,b in zip(e,e[1:]))>=40 for e in events)
    index[name] = groups
    register(name, [[e] for e in events], 20000, len(events)*1600 + 1,  # observe stop on the tick after the last window
             list(range(0,len(events)*1600,1600)), 1060)
assert len(index)==32

iris = {str(i):list(map(float,x.split())) for i,x in
        enumerate((frozen/'iris_delays.txt').read_text().splitlines(),1)}
assert len(iris)==150
iris['mean'] = [(a+b)/2 for a,b in zip(iris['51'],iris['61'],strict=True)]
with (frozen/'patterns.csv').open() as stream:
    patterns = list(csv.reader(stream))[1:]
    assert len(patterns)==17
    for key,*v in patterns:
        assert iris[key] == list(map(float,v)), key
for key, delays in iris.items():
    for mode in [0,2]:
        tag = 'I' + key.zfill(3) + '_%02d' % mode
        times = [.1 + (math.floor(x*10000+.5)/10000 if mode==2 else x) for x in delays]
        ticks = [next(i for i in range(640) if i*500/1e6 >= x) for x in times]
        raw = [math.ceil((x-1e-12)*2000) for x in times]
        sample = [[i] for i in ticks]
        register(tag+'_source',[sample],2000,640,mode=mode,delays=delays)
        register(tag+'_grid',[sample],2000,640)
        register(tag+'_raw',[[[i] for i in raw]],2000,640,absolute_seconds=times)

(out/'groups.json').write_text(json.dumps(index,sort_keys=True))
spec = out/'cases.json'
spec.write_text(json.dumps(cases,sort_keys=True))
print('cases', len(cases), digest(spec), digest(out/'groups.json'))

def audit(name):
    c = cases[name]
    assert shutil.disk_usage(out).free > 50*1024**3
    env = dict(os.environ,QT_QPA_PLATFORM='offscreen',TIMELEARNER_EXECUTION_OUTPUT=str(out/name))
    with (out / (name+'.log')).open('xb') as log:
        subprocess.run([exe,spec,name,out/name],cwd=out,env=env,stdout=log,
                       stderr=subprocess.STDOUT,check=True,timeout=180)
    report = check(name,c,out)
    if c['legacy']<0:
        n = len(c['samples'][0])
        width = c['hz']//1000
        prev = [0.]*n
        err = 0.
        with (out/(name+'.trace.csv')).open() as a, (out/(name+'.read.csv')).open() as b:
            for row,rec in zip(csv.DictReader(a),csv.DictReader(b),strict=True):
                assert row['tick']==rec['tick'] and row['line']==rec['line']
                j = int(rec['line'])-1
                val = float(row['level'])
                assert val==float(rec['read'])==float(row['synapse'])
                p = float(rec['pre'])
                u = width*p - (width-1)*prev[j]
                assert math.isfinite(u) and abs(u-val)<1.e-12, (name,j,row['tick'],val,u)
                err = max(err,abs(u-val))
                prev[j] = p
        report['max_residual'] = err
    return report

def guarded(name):
    try:
        return audit(name)
    except Exception:
        return dict(case=name,error=traceback.format_exc())

with ThreadPoolExecutor(max_workers=3) as pool, (out/'results.jsonl').open('x') as stream:
    names = list(cases)
    bad = []
    for k in range(0,len(names),12):
        for res in pool.map(guarded,names[k:k+12]):
            print(json.dumps(res),file=stream,flush=True)
            if 'error' in res:
                bad.append(res['case'])
                print(res['case'],res['error'][-520:])
        print('completed',min(k+12,len(names)), 'errors',len(bad))
        if len(bad)>=10:
            break
    if bad:
        raise SystemExit(1)
