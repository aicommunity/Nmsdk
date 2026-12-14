"""Recompute the evidence from the saved numerical records."""
from new_syn_results import compare,readrows
from new_syn_control import check
from new_syn import out,spec,np,hashlib
import csv


def verify_runs(name,patterns,rates):
    rows=list(readrows(out/(name+'.csv')))
    assert len(rows)==len(patterns)*len(rates)*2
    for pattern in patterns:
        for hz in rates:
            data=dict(np.load(out/f'{pattern}-{hz}.npz'))
            h=hashlib.sha256()
            assert np.array_equal(data['tick'],np.arange(hz//5))
            assert np.max(abs(data['clock']-(data['tick']+1)/hz))<1e-12
            for k,v in sorted(data.items()):
                assert np.isfinite(v).all() and v.shape==(hz//5,)
                h.update(k.encode()+b'\0'+v.tobytes())
            found=[r for r in rows if int(r['Hz'])==hz and r.get('input','control')==pattern]
            assert [r['trial'] for r in found]==['1','2']
            assert all(int(r['signals'])==len(data) and int(r['samples'])==hz//5 and
                       r['sha256']==h.hexdigest() for r in found)


def test_archive():
    verify_runs('Repeat',['pulse','silent'],spec['Hz'])
    verify_runs('Control-Runs',['control'],spec['unfiltered']['Hz'])
    tables={k:v for k,(_,v) in compare().items()}
    tables['Control']=check()
    for name,rows in tables.items():
        with (out/(name+'.csv')).open(encoding='utf-8-sig') as f:
            saved=list(csv.reader(f))[1:]
        assert saved==[['' if x is None else str(x) for x in r] for r in rows],name
    assert len(tables['Response'])==84
    assert len(tables['Control'])==18
    for hz,ns,pair,*metrics,ok in tables['Control']:
        assert bool(ok)==(ns==3 or hz==128000 or pair=='reference-MATLAB')
    for ns in [1,3]:
        errors=[r[-3] for r in tables['Control'] if r[1:3]==[ns,'native-MATLAB']]
        assert all(.45<b/a<.55 for a,b in zip(errors,errors[1:]))


if __name__=='__main__':
    test_archive()
    print('NewSyn whole-cell controls passed')
