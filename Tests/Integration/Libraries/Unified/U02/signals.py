"""Cross-check measured inputs from U01 playback against PulseLib's equation reference.
Keep all geometries fixed, including failed candidates. Use the archived threshold
only for the last, separate replay of the held-out cases.
"""
from pathlib import Path
from collections import defaultdict
import csv
import hashlib
import json
import math
import subprocess
import sys
import time

assert sys.platform=='linux' and not sys.flags.optimize
out = Path('summary')/sys.argv[1]
out.mkdir()
print('start',time.time())
path = Path('work')
assert hashlib.sha256((path/'packets.jsonl').read_bytes()).hexdigest()=='2c7585808ead24b915c7884665e7a29a4b8507c219dd54fa43c67f2ad6b66e59'
assert hashlib.sha256((path/'groups.json').read_bytes()).hexdigest()=='9b3cba475abc595e7f2ec5a06ea80a783dada67bcb2c7c86cdfa536e19f9ac7a'
groups = json.loads((path/'groups.json').read_text())
measured = {}
for line in (path/'packets.jsonl').read_text().splitlines():
    r = json.loads(line)
    name = r['case']
    edges, = r['measured']
    assert len(edges)==4*r['samples'] and all(w==20 for t,w in edges)
    delivered = [[edges[4*i+k][0]-1600*i for k in range(4)] for i in range(r['samples'])]
    assert delivered==[e for k in ('train','calibration','repeat','boundary','remote','positive')
                       for e in groups[name][k]]
    assert name not in measured
    measured[name] = delivered
assert len(measured)==32

def rows(f):
    with (path/f).open(encoding='utf-8-sig',newline='') as stream:
        return list(csv.DictReader(stream,delimiter=';'))

def geometry(r,axon):
    q = json.loads(r['request'])
    if axon:
        assert q['synapse_ohms']==[86000000]*4
        assert q['gain']==2.1598832842500046 and q['turn_on']==.019279869369902336
        return q['unit_links']
    assert q['resistance']==86000000 and q['middle_contacts']==q['distal_scale']==q['middle_scale']==1
    return [q['tip'],q['length'],q['site'],1]

assignment = {}
panel = defaultdict(list)
search = defaultdict(list)
for s,name in [('G','attempts'),('H','assignments')]:
    for r in rows(f'ref/{s}-{name}.csv'):
        assert r['source'] not in assignment
        assignment[r['source']] = r
    for table,d in [('search',search),('presentations',panel)]:
        for r in rows(f'ref/{s}-{table}.csv'):
            d[r['source']].append(r)

inputs = out/'input.txt'
expected = {}
with inputs.open('x') as stream:
    for r in rows('check.csv'):
        src = r['source']
        a = assignment[src]
        events = measured[a['task']]
        axon = a['method']=='A'
        g = [20,int(a['t2']),int(a['t3']),520]
        assert g==events[-42] and len(search[src])==int(r['passes'])
        def emit(i,record,e,ref,threshold=0.):
            assert (src,i) not in expected
            print(src,i,int(axon),threshold,len(e),*geometry(record,axon),*g,
                  *(t for p in e for t in p),file=stream)
            expected[src,i] = ref
        for i,p in enumerate(search[src]):
            assert int(p['step'])==i
            emit(i,p,events[:-44],[float(p['score'])])
        emit(-1,a,events[:-42],[float(a['high']),float(a['low'])])
        if a['state']=='model':
            ticks = [int(p['events']) if p['events'] else -1 for p in panel[src]]
            assert len(ticks)==42
            emit(-2,a,events[-42:],ticks,float(a['theta']))
        else:
            assert not panel[src]

exe = out/'signals'
subprocess.run(['g++','-std=c++17','-O3','-ffp-contract=off','tools/signals.cpp','-o',exe],check=True)
with inputs.open() as inf,(out/'responses.txt').open('x') as outf:
    subprocess.run([exe],stdin=inf,stdout=outf,check=True)
report = dict(probes=0,bounds=0,controls=0,max_score_error=0.,max_bound_error=0.,differences=[])
for line in (out/'responses.txt').read_text().splitlines():
    src,step,*obs = line.split()
    i = int(step)
    ref = expected.pop((src,i))
    if i==-2:
        report['controls'] += len(ref)
        for k,(tick,x) in enumerate(zip(ref,obs,strict=True)):
            if int(x)!=tick:
                report['differences'].append([src,i,k,tick,x])
    else:
        metric = 'max_bound_error' if i==-1 else 'max_score_error'
        report['bounds' if i==-1 else 'probes'] += 1
        assert len(obs)==3
        v = list(map(float,obs[:2] if i==-1 else obs[2:]))
        diff = max(abs(a-b) for a,b in zip(v,ref,strict=True))
        assert math.isfinite(diff)
        report[metric] = max(report[metric],diff)
        if diff>1.e-10:
            report['differences'].append([src,i,ref,v])
assert not expected
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
print(report['probes'],report['bounds'],report['controls'],report['max_score_error'],report['max_bound_error'],
      len(report['differences']),report['differences'][:2])
print('end',time.time())
assert (report['probes'],report['bounds'],report['controls'])==(330,96,3738)
assert not report['differences']
