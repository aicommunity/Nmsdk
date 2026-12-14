"""Resolve each inherited Rdk file to its last content transition on the matching lineage."""
import csv,subprocess
from pathlib import Path
base=Path('Docs/Audit/Branch-History')
def git(*args):
    return subprocess.check_output(['git','-C','.lab/history/Rdk.git',*args]).decode('utf8',errors='replace')
def blob(sha,path):
    record=git('ls-tree',sha,'--',path).split()
    return record[2] if record else '0'*40
with (base/'Parent-Comparison.csv').open(encoding='utf-8-sig') as f:
    rows=[r for r in csv.DictReader(f) if r['repository']=='Rdk']
assert len(rows)==132
reports=[]
for r in rows:
    sha,path,parent=r['commit'],r['path'],r['parent']
    if r['same']=='True':
        assert r['result']=='inherited' and r['parent_blob']==r['result_blob']
        continue
    parents=git('show','-s','--format=%P',sha).split()
    assert parents[int(r['parent_index'])-1]==parent and blob(parent,path)==r['parent_blob']
    assert blob(sha,path)==r['result_blob']
    matched=[p for p in parents if p!=parent and blob(p,path)==r['result_blob']]
    assert bool(matched)==(r['result']=='inherited')
    source=matched[0] if matched else sha
    tip=git('log','-1','--format=%H',source,'--',path).strip()
    assert tip and blob(tip,path)==r['result_blob']
    original=git('show','-s','--format=%P',tip).split()
    assert all(blob(p,path)!=r['result_blob'] for p in original)
    label=git('show','-s','--format=%as %s',tip).strip()
    reports.append([sha,path,parent,r['parent_blob'],r['result_blob'],r['result'],' '.join(matched),tip,len(original),label])
assert len(reports)==80
with (base/'Rdk-Origins.csv').open('w',encoding='utf8',newline='') as f:
    csv.writer(f,lineterminator='\n').writerows([['commit','path','parent','before','after','result','matching_parent','source','source_parents','date_subject'],*reports])
