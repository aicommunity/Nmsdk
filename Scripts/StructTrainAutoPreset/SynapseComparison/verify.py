"""Recheck both archives without running executables or using cached work."""
import tempfile
import matrix
from matrix import *
from collect import value,hashlib,zipfile,math

def restore(root,archive,prior):
    with zipfile.ZipFile(archive/'observations.zip') as z:
        index=json.loads(z.read('index.json'))
        for name,h in index['sha256'].items():
            if prior and ('-A-' not in name or name.split('/')[0].split('-')[-1] not in {'1','2','3','stock'}):continue
            f=(root/name).resolve()
            assert f.is_relative_to(root.resolve())
            data=z.read(index['duplicates'].get(name,name))
            assert hashlib.sha256(data).hexdigest()==h
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes(data)

def validate():
    data=json.loads((out/'results.json').read_text())
    assert len(data)==234
    oracle=list(csv.reader((old/'nominal.csv').open()))
    uniform=[[a[k] for k in ('key','input','D','T','S','R','C','ref','amp')] for a in rec if a['scheme']=='Equal']
    assert uniform==[a[:9] for a in oracle] and len(uniform)==65
    versions=json.loads((old/'version.json').read_text())['files']
    for a in data:
        l,k,m,r=(a[x] for x in ('scheme','key','mode','rep'))
        b=value(l,k,m,r)
        for key in a:
            if key=='source':continue
            if type(b[key])==float:assert math.isclose(a[key],b[key],abs_tol=1.e-12),(l,k,m,r,key)
            else:assert a[key]==b[key],(l,k,m,r,key)
        for rep in ([1,'1-stock'] if r==1 else [r]):
            j=json.loads((folder(l,k,m,rep)/'result.json').read_text())
            assert j['exe']==versions['NeuroModelerConsole.exe' if rep=='1-stock' else 'APValidation.exe']
            assert j['exit']==0 and j['inputs']=={f:sha(base/l/k/m/f) for f in j['inputs']}
    assert len({(a['scheme'],a['key'],a['mode'],a['rep']) for a in data})==234
    print('234 diagnostics, 78 native controls, 65 default recommendations OK')

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as temp:
        matrix.work=Path(temp)
        restore(matrix.work,out,False)
        restore(matrix.work/'SynMixed',old,True)
        validate()
