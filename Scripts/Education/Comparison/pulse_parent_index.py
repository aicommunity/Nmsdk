"""Require a subject review for every changed parent and recheck all Git objects."""
from pathlib import Path
import csv,subprocess
b=Path('Docs/Audit/Branch-History')
def readcsv(name):
    with (b/(name+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
seen={}
for f in ['Ion','Synapse','Zone','Membrane','Prototype']:
 for r in readcsv(f+'-Parents'):
  k=r['commit'],r['parent'],r.get('path','Core/NPulseSynapse.cpp' if f=='Synapse' else 'Core/NPulseLibrary.cpp')
  assert k not in seen
  seen[k]=f,r
allrows=[r for r in readcsv('Parent-Comparison') if r['repository']=='Nmsdk-PulseLib']
key=lambda r:(r['commit'],r['parent'],r['path'])

assert set(seen)<=set(map(key,allrows))
assert len(allrows)==len(set(map(key,allrows)))==140
specs=[]
for r in allrows:
    specs.extend([r['commit']+'^'+r['parent_index'],r['parent']+':'+r['path'],r['commit']+':'+r['path']])
result=subprocess.check_output(['git','-C','.lab/history/Nmsdk-PulseLib.git','cat-file','--batch-check=%(objectname) %(objecttype)'],
                               input=('\n'.join(specs)+'\n').encode()).decode().splitlines()
assert len(result)==len(specs)
report=[]
for i,r in enumerate(allrows):
    k=key(r)
    old,new=r['parent_blob'],r['result_blob']
    assert result[3*i:3*i+3]==[r['parent']+' commit',old+' blob',new+' blob']
    same=old==new
    assert same==(r['same']=='True')
    if k in seen:
        family,entry=seen[k]
        if 'before' in entry:assert (entry['before'],entry['after'])==(old,new)
        decision=entry.get('group') or entry['decision']
        document=family+'-RU.md'
    else:
        assert same and r['result']=='inherited'
        decision='same_as_parent'
        document='Pulse-Review-RU.md'
    report.append([*k,r['parent_index'],r['witness_ref'],old,new,same,decision,document])
assert sum(not r[7] for r in report)==112
with (b/'Pulse-Review.csv').open('w',encoding='utf8',newline='') as f:
    csv.writer(f,lineterminator='\n').writerows([['commit','parent','path','index','ref','before','after','same','decision','report'],*report])
