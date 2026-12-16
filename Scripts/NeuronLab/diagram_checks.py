"""Collect isolated Qt diagram checks and compare complete recordings with the baseline."""
import json
import re
import shutil
import sys
from pathlib import Path
from PIL import Image

root=Path(__file__).resolve().parents[2]
docs=root/'Docs/GUI/NeuronLab'
build=Path(sys.argv[1])
label=sys.argv[2]
science=Path(sys.argv[3])
def log(mode,job=0):
    path=build/(mode+label)/str(job)/'tests.log'
    lines=path.read_text(encoding='utf-8').splitlines()
    bad=[line for line in lines if line.startswith(('FAIL ','ERROR ','CLIP ','OVERLAP '))]
    assert not bad,(path,bad[:5])
    return lines

expected={r['id']:r['sha'] for r in json.loads((docs/'checks.json').read_bytes()) if r['cycle']==0}
records=json.loads((science/'checks.json').read_bytes())
assert len(records)==len(expected)==68
signals=0
for r in records:
    assert r['sha']==expected[r['id']] and r['finite'],r['id']
    assert all(v==0 for v in r['signals'].values())
    signals+=len(r['signals'])
assert signals==155
levels=log('levels')
assert len([l for l in levels if l.startswith('OK all nodes ')])==68
assert 'OK no overlap' in levels
scope_count=sum(l.startswith('OK scope ') for l in levels)
assert scope_count==1187
for f in (build/('levels'+label)/'0').glob('level-*.png'):
    with Image.open(f) as image:
        image.verify()
assert len(list((build/('levels'+label)/'0').glob('level-*.png')))==68
checks={}
for name in ['layoutEdit','handoff']:
    lines=log(name)
    assert lines[-1]=='DONE'
    checks[name]=[l[3:] for l in lines if l.startswith("OK ") and not l.startswith("OK wait ")]
shots={}
for i in range(8):
    controls=log('switches',i)
    assert controls[-1]=='DONE' and 'OK all switches stable' in controls
    assert 'OK same diagram toolbar and canvas origin' in controls
    assert 'OK measurement interval retained' in controls
    positions={}
    for line in controls:
        m=re.fullmatch(r'OK (.+) (-?\d+),(-?\d+) -> (-?\d+),(-?\d+)',line)
        if m:
            x,y,x2,y2=map(int,m.groups()[1:])
            assert (x,y)==(x2,y2),(i,line)
            positions[m[1]]=[x,y]
    assert {'diagram on','diagram off','plot on','plot off','panel switch','panel restore',
            'reference','delta','zoom','history','add favourite','single response'}<=positions.keys()
    assert len(positions)==27,(i,positions)
    checks.setdefault('switches',{})[i]=positions
    for name in ['article','plain','graph']:
        with Image.open(build/('switches'+label)/str(i)/(name+'.png')) as image:
            image.verify()
    nav=log('hierarchy',i)
    assert nav[-1]=='DONE' and 'OK navigation leaves experiment intact' in nav
    steps=[line[3:].rstrip(' ·') for line in nav
           if line.startswith("OK ") and not line.startswith(("OK node ","OK tool "))]
    if i==0:
        checks['hierarchy']=steps
    assert steps==checks['hierarchy'],(i,steps)
    assert sum(step.startswith("readout fits ") for step in steps)==18
    for name in ['tree','inside','floating','sections-back','returned']:
        with Image.open(build/('hierarchy'+label)/str(i)/(name+'.png')) as image:
            image.verify()
    lines=log('diagram',i)
    assert lines[-1]=='DONE' and 'OK visible activity' in lines
    folder=build/('diagram'+label)/str(i)
    for name in ['tree','dendrite','synapses','split','separate','six','loop','cable','sections','activity']:
        with Image.open(folder/(name+'.png')) as image:
            if name=='tree':shots[i]=image.size
            image.verify()

for i,name in [(0,'tree'),(0,'synapses'),(1,'six'),(2,'loop'),(5,'split'),(6,'tree'),(0,'cable'),(0,'activity')]:
    image=name+'.png'
    shutil.copyfile(build/('diagram'+label)/str(i)/image,docs/'Screenshots'/('scheme-'+str(i)+'-'+image))
shutil.copyfile(build/('layoutEdit'+label)/'0/recorded-sections.png',docs/'Screenshots/scheme-sections.png')
for name in ['plain','graph']:
    shutil.copyfile(build/('switches'+label)/'0'/(name+'.png'),docs/'Screenshots'/('controls-'+name+'.png'))
report=dict(qt='Windows, Qt 5.15.2, Release, offscreen',levels=scope_count,overlaps=0,
            recordings=len(records),signals=signals,windows=shots,checks=checks,
            traces={r['id']:r['sha'] for r in sorted(records,key=lambda r:r['id'])})
(docs/'DiagramChecks.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print(scope_count,'levels',signals,'signals',shots)
