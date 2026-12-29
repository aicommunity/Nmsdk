"""Additional G/H check on the packet node. Compare first threshold crossings.
Compare the 41 separate controls and the repeated target in the stored order.
The passive trace does not simulate subsequent spikes of the native soma.
"""
from pathlib import Path
import csv
import hashlib
import json
import random
import sys
import time
from collections import Counter, defaultdict

root = Path.cwd()
work = root/'work'
sys.path.insert(0,str(work))
import numpy as np
from tm import panel
from learn import Trainer
from final import Learner, PAIR

assert sys.platform=='linux' and not sys.flags.optimize
assert hashlib.sha256((work/'groups.json').read_bytes()).hexdigest() == '9b3cba475abc595e7f2ec5a06ea80a783dada67bcb2c7c86cdfa536e19f9ac7a'
groups = json.loads((work/'groups.json').read_text())
dest = root/'summary'/sys.argv[1]
dest.mkdir()
print('start',time.time())
def rows(f):
    with (work/f).open(encoding='utf-8-sig',newline='') as stream:
        return list(csv.DictReader(stream,delimiter=';'))

def write(name,items):
    with (dest/name).open('x',newline='') as stream:
        w = csv.DictWriter(stream,fieldnames=list(items[0]))
        w.writeheader()
        w.writerows(items)

def packets(series):
    text = (work/f'tasks/{series}.txt').read_text().strip()
    catalog = {}
    while text:
        entry,end = json.JSONDecoder().raw_decode(text)
        task = entry[0]
        assert task['name'] not in catalog
        catalog[task['name']] = entry
        text = text[end:].strip()
    return catalog

tasks = {**packets('G'),**packets('H')}
assert len(tasks)==36 and set(groups)=={s for s in tasks if int(s[1:])<=16}
train,calibration,ctrl = {},{},{}
overlap = []
splits = []
assignments = {}
presented = defaultdict(list)
for series,src in [('G','attempts'),('H','assignments')]:
    for row in rows(f'ref/{series}-{src}.csv'):
        assert row['source'] not in assignments
        assignments[row['source']] = row
    for row in rows(f'ref/{series}-presentations.csv'):
        presented[row['source']].append(row)

class SeenLearner(Learner):
    # Observation only. Preserve the original scan, candidates and stopping rule.
    def scan(self,p):
        have = {e for e,_ in self.rows}
        self.seen.update(e for e in PAIR if distance(e,self.g)>=30 and e not in have)
        return super().scan(p)

def distance(e,g):
    return max(abs(a-b) for a,b in zip(e,g,strict=True))

known = {}
for k in range(32):
    for row in rows(f'gh-{k:02d}.csv'):
        key = (row['task'],row['method'])
        assert key not in known
        known[key] = row
assert len(known)==96
for name,batch in groups.items():
    t,h = tasks[name][:2]
    g = tuple(t['target'])
    train[name] = panel(g)
    if 'order_seed' in t:
        random.Random(t['order_seed']).shuffle(train[name])
    calibration[name] = [(tuple(e),distance(e,g)<=10) for e in t['cal']['T']]
    assert [list(e) for e,_ in train[name]] == batch['train']
    assert [list(e) for e,_ in calibration[name]] == batch['calibration']
    assert batch['repeat']==[list(g)]
    ctrl[name] = [tuple(e) for label in ('boundary','remote','positive') for e in h[label]]
    assert ctrl[name]==[tuple(e) for label in ('boundary','remote','positive') for e in batch[label]]
    assert len(set(ctrl[name]))==41
    assert [len(h[k]) for k in ('boundary','remote','positive')]==[16,16,9]
    assert all(30<=distance(e,g)<=40 for e in h['boundary'])
    assert all(40<distance(e,g) for e in h['remote'])
    assert all(2<=distance(e,g)<=10 for e in h['positive'])
    tr = {e for e,_ in train[name]}
    cal = {e for e,_ in calibration[name]}
    test = set(ctrl[name])
    splits.append(dict(task=name,train=len(tr),cal=len(cal),control=len(test),
                       train_cal=len(tr&cal),train_control=len(tr&test),cal_control=len(cal&test)))
    for kind in ('indep','branch','axon'):
        net = SeenLearner(g,kind)
        net.seen = set()
        net.run()
        ref = known[name,'F-'+kind]
        assert net.passes==int(ref['passes']) and net.shown==int(ref['shown'])
        assert tuple(map(int,ref['sites'].split()))==net.best.S[0]
        assert tuple(map(int,ref['counts'].split()))==net.best.S[1]
        extra = {e for e,_ in net.rows}
        overlap.append(dict(task=name,method=kind,training=len(extra),seen=len(net.seen),
                            train_control=len(extra&test),scan_control=len(net.seen&test),
                            overlap=sorted(test&(extra|net.seen|cal))))
write('splits.csv',splits)
write('known-overlap.csv',overlap)
print('split', {field:sum(r[field] for r in splits) for field in splits[0] if field!='task'})
print('known overlap', [r for r in overlap if r['overlap']])

output = []
for r in rows('check.csv'):
    src = r['source']
    a = assignments[src]
    name = a['task']
    g = tuple(tasks[name][0]['target'])
    assert g==(20,int(a['t2']),int(a['t3']),520)
    trained = Trainer(train[name],a['method']=='A',contacts=a['variant']=='h_pair').run()
    assert str(trained.best.S)==r['S'] and len(trained.log)==int(r['passes'])
    up,lo,theta = trained.threshold(calibration[name],groups=a['variant']=='h_groups')
    assert abs(float(a['high'])-up)<1.e-10 and abs(float(a['low'])-lo)<1.e-10
    assert bool(theta)==(a['state']=='model')
    if not theta:
        assert not presented[src]
        continue
    assert abs(float(a['theta'])-theta)<1.e-10
    model = trained.model(trained.best.S)
    assert len(presented[src])==42
    for i,(p,e) in enumerate(zip(presented[src],[g]+ctrl[name],strict=True)):
        assert e==(20,int(p['t2']),int(p['t3']),520), (src,i,p,e)
        assert p['case']==('repeat' if i==0 else f'i{i-1:02d}')
        assert (distance(e,g)<=10)==(p['label']=='accept')
        v,_ = model.trace(e,T=1600)
        ticks = np.flatnonzero(v>=theta)
        first = str(int(ticks[0])) if len(ticks) else ''
        expected = p['events'].split()[0] if p['events'] else ''
        output.append(dict(source=src,case=p['case'],group=p['group'],t2=e[1],t3=e[2],
                           expected=expected,observed=first,same=int(expected==first),
                           label=p['label'],correct=int((520<=int(first)<=1020 if first else False)
                           if p['label']=='accept' else not first),prior_correct=p['correct']))
write('timing.csv',output)
counts = Counter((r['group'],r['same'],r['correct'],r['prior_correct']) for r in output)
print('first crossings',len(output),counts)
print('end',time.time())
assert len(output)==89*42 and all(r['same'] for r in output)
assert all(r['correct']==int(r['prior_correct']) for r in output)
