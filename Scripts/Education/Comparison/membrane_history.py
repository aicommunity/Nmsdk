"""Compare feedback and calculation order for all changed membrane/neuron parent pairs."""
import csv,hashlib
from pathlib import Path
base=Path('Docs/Audit/Branch-History')
def readcsv(name):
    with (base/(name+'.csv')).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))
import re,subprocess
repo='.lab/history/Nmsdk-PulseLib.git'
def git(*args):
 return subprocess.check_output(['git','-C',repo,*args]).decode('latin1')
pairs=[r for r in readcsv('Parent-Comparison') if r['path'] in ['Core/NPulseMembrane.cpp','Core/NPulseNeuron.cpp'] and r['same']!='True']
def method(src,fn):
 m=re.search(r'::'+fn+r'\s*\([^)]*\)\s*\{(.*?)\n\}',src,re.S)
 return re.sub(r'\s+','',re.sub(r'//[^\n]*','',m[1])) if m else ''

groups={
 'diagnostic':['aaa8b9e1'],'comments':['9f3c5131'],
 'geometry':['70b8581d','61815884','5bea09d8','7089ecca','dc14cc2b'],
 'index':['4af81842','a81073c4'],'profiles':['77cc52d0','e2757148','95c94176'],
 'manual':['6b2b9a9b','5423fc32'],'duration':['4feda750','5834f281'],
 'activation':['28207383','746ea9ff'],'parameters':['6f8342a5','f50c5341'],
 'ownership':['ccbbb28c','f4aea76c','9adedb3c','d8a07ac3','f6fdcb5c','603710bb','7baca5e4','c4d5d5ff'],
 'links':['22432741','80955367']}
categories={c:k for k,cs in groups.items() for c in cs}
rows=[]
def signature(x):
    return hashlib.sha256(x.encode('latin1')).hexdigest()
for r in pairs:
    category=categories[r['commit'][:8]]
    x,y=[git('cat-file','blob',r[v+'_blob']) for v in ('parent','result')]
    def extract(src):
        order=method(src,'UpdateComputationOrder')
        links=''.join(''.join(l.split()) for l in src.splitlines() if 'InputFeedbackSignal' in l)
        if category=='links':
            assert not order and not links and 'BranchDendrite' in src
            return 'legacy','legacy'
        assert order and links
        if r['path'].endswith('Membrane.cpp'):
            calc=method(src,'ACalculate2')
            gain=method(src,'SetFeedbackGain')
            assert 'Feedback=' in calc and gain
            links+=calc+gain
        return signature(links.replace("GetThisAsSharedContainer()","this")),signature(order)
    a,b=extract(x)
    c,d=extract(y)
    assert a==c and (b!=d)==(category in ('diagnostic','index','manual')),r
    rows.append([r['commit'],r['parent'],r['path'],r['witness_ref'],category,a,b,d,b!=d if b!="legacy" else "NA"])
assert len(rows)==38
with (base/'Membrane-Parents.csv').open('w',newline='',encoding='utf8') as fp:
    csv.writer(fp,lineterminator='\n').writerows([['commit','parent','path','ref','group','feedback_sha256','order_before','order_after','order_changed'],*rows])
