"""Technical sensitivity check. Substitute measured first edges only in R01 learn()."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import types
import os
from collections import Counter

assert sys.platform=='linux' and not sys.flags.optimize
base = Path.cwd()
sys.path.insert(0,str(base/'work'))
import classic
import numpy as np

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

assert sha(base/'work/classic.py')==sha(base/'frozen/classic.py')
out = base/'summary'/sys.argv[1]
out.mkdir()
fronts = base/'work/fronts.csv'
vectors = {}
with fronts.open() as stream:
    for r in csv.DictReader(stream):
        k = (int(r['mode']),r['key'])
        v = vectors.setdefault(k,{a:[] for a in ('source','grid','raw')})
        for a,vec in v.items():
            assert len(vec)+1==int(r['line'])
            vec.append(int(r[a]))
assert len(vectors)==302
for (m,key),v in vectors.items():
    d = classic.X[[50,60]].mean(0) if key=='mean' else classic.X[int(key)-1]
    ref = classic.fronts(0,np.round(d,4) if m==2 else d)
    assert list(ref)==v['source']==v['grid']
    assert len(v['source'])==5
    v['raw_with_source_calibration'] = v['raw'][:4]+v['source'][4:]

def replay(ticks,x,ds,ss,rule,m):
    def first(start,delays):
        assert start==0 and len(delays)==5
        return np.array(ticks)
    original = classic.learn
    # A private copy of the function globals for this call. No edits to the archived module.
    fn = types.FunctionType(original.__code__,dict(original.__globals__,fronts=first),
                            original.__name__,original.__defaults__,original.__closure__)
    return fn(x,ds,ss,rule=rule,order=min(m,1),digits=4 if m==2 else None)

with (base/'frozen/ref/measured.csv').open() as stream:
    measured = [r for r in csv.DictReader(stream) if r['set'] not in ('order150','all150')]
assert len(measured)==143
outside = os.environ.get('U02_OUTSIDE')=='1'
if outside:
    with (base/'frozen/panel.csv').open() as stream:
        measured = [dict(r, N=r['iterations'], **{'set':r['rule']+'-unit'})
                    for r in csv.DictReader(stream)
                    if r['kind']=='iris' and int(r['key']) not in {22,37,45,51,60,61,64,84,90,111,129,134}
                    and r['order']=='0' and r['start']=='unit']
    assert len(measured)==len({(r['key'],r['set']) for r in measured})==276
records = []
for r in measured:
    key,name = r['key'],r['set']
    m = int(name[-1]) if name.startswith('cold') else 0
    v = vectors[2 if m==2 else 0,key]
    x = classic.X[[50,60]].mean(0) if key=='mean' else classic.X[int(key)-1]
    initial = [list(map(int,r[a].split())) for a in ('D0','S0')]
    rule = 'equal' if name.startswith('equal') else 'mixed'
    for channel,ticks in v.items():
        g = replay(ticks,x,*initial,rule,m)
        done = g[-1] is not None
        z = g[-1] if done else g[-2]
        d,s = (' '.join(map(str,z[a])) for a in ('D','S'))
        n = len(g) if done else len(g)-1
        same = (done and d==r['D'] and s==r['S'] and n==int(r['N']))
        if channel in ('source','grid'):
            assert same, (channel,key,name)
        records.append(dict(key=key,scheme=name,channel=channel,done=int(done),same=int(same),
                            d_changed=int(d!=r['D']),s_changed=int(s!=r['S']),n_changed=int(n!=int(r['N'])),
                            ref_d=r['D'],d=d,ref_s=r['S'],s=s,ref_n=r['N'],n=n))
with (out/'pairs.csv').open('x',newline='') as stream:
    w = csv.DictWriter(stream,fieldnames=list(records[0]))
    w.writeheader()
    w.writerows(records)
report = dict(measurements=sha(fronts),model_sha256=sha(base/'work/classic.py'),outside=outside,matched_first=len(vectors))
for channel in vectors[0,'51']:
    subset = [r for r in records if r['channel']==channel]
    report[channel] = {k:sum(r[k] for r in subset) for k in ('done','same','d_changed','s_changed','n_changed')}
    report[channel]['affected_keys'] = sorted({r['key'] for r in subset if not r['same']})
    report[channel]['affected_by_scheme'] = Counter(r['scheme'] for r in subset if not r['same'])
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
print(report)
