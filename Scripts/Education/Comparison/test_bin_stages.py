"""Verify every staged scalar and indexed array against the prior decision and its historical class."""
from bin_stages import read,stages,out,number,csv,gzip,Counter,defaultdict


def test_stages():
    with gzip.open(out/'Bin-Stages.csv.gz','rt',encoding='utf-8-sig') as f:
        detail=list(csv.DictReader(f))
    prior={}
    for filename,kind in [('Configuration-Decisions','scalar'),('Array-Decisions','array')]:
        for r in read(filename):
            k=r['project'],r['xpath'],r.get('index','0'),kind
            assert k not in prior
            prior[k]=(r['owner'],r['action'],r.get('pre_bfb7',r.get('original')),r.get('post_bfb7',r.get('after')))
    paths=defaultdict(set)
    for r in read('Bin-Blob-Review'):
        paths[r['candidate']].add((r['commit'][:10],r['old_path']))
    expected={(c,p,*k) for k in prior for c,p in paths.get(k[0],())}
    assert len(detail)==len(expected)==20137
    seen=set()
    counts=defaultdict(Counter)
    for r in detail:
        target=r['candidate'],r['xpath'],r['index'],r['kind']
        key=r['commit'],r['source'],*target
        assert key not in seen
        seen.add(key)
        assert tuple(r[k] for k in ['owner','action','original','resaved'])==prior[target]
        assert r['parent_text']==r['alternative_text']
        assert r['reviewed_text']==r['current_text']
        for stage in stages:
            assert r[stage+'_class']==r['owner']
            v=number(r[stage+'_text'])
            status=('original' if v==number(r['original']) else 'resaved' if v==number(r['resaved']) else 'other')
            assert r[stage+'_status']==status
            if r['action']=='restore':
                restored=stage in ('current','reviewed') or (stage=='first_fix' and r['kind']=='scalar')
                assert status==('original' if restored else 'resaved')
            else:
                assert float(v)==float(number(r['resaved']))
            counts[r['commit'],r['source'],r['candidate'],stage,r['kind'],r['action']][status]+=1
    assert seen==expected
    for r in read('Bin-Stages'):
        c=counts.pop(tuple(r[k] for k in ['commit','source','candidate','stage','kind','action']))
        assert sum(c.values())==int(r['properties'])
        for status in ['original','resaved','other','missing_or_class']:
            assert c[status]==int(r[status])
        assert r['pass']==(str(c['original']==sum(c.values())) if r['action']=='restore' else '')
    assert not counts


if __name__=='__main__':
    test_stages()
    print('Bin historical paths, classes, scalars and arrays verified')
