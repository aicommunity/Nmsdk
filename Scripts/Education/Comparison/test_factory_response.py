"""Verify the stored factory exports, readback, repeat logs and profile index."""
import csv
import gzip
import json
from collections import defaultdict
from factory_response import analyze, flatten, hashlib, names, np, out, rates, variants, xml
from project_controls import links
from profile_coverage import coverage, fields, rows


def test_registration():
    archive=json.loads(gzip.decompress((out/'Factory.json.gz').read_bytes()))
    docs=[xml.fromstring(archive['readback/'+n+'_00.xml'].encode()) for n in ('Model','Parameters')]
    saved=rows(out/'Readback.csv')
    wiring=rows(out/'Connections.csv')
    assert len(saved)==5444 and len(wiring)==330
    prototypes=rows(out/'Prototypes.csv')
    assert [r['id'] for r in prototypes]==list(names)
    for r in prototypes:
        uid=r['id']
        raw=archive[uid+'/factory.xml']
        assert hashlib.sha256(raw.encode('cp1251')).hexdigest()==r['factory_sha256']
        obj=xml.fromstring(raw.encode())[0]
        stages=defaultdict(dict)
        for t in csv.DictReader(archive[uid+'/trace.tsv'].splitlines(),delimiter='\t',quoting=csv.QUOTE_NONE):
            key=t['component'],t['property']
            stage=stages[t['stage']]
            assert key not in stage
            stage[key]=t['class'],t['value']
        assert set(stages)=={'prototype','TakeObject','Build','Reset'}
        assert all(s==stages['prototype'] and len(s)==int(r['fields_per_stage']) for s in stages.values())
        ref=flatten(obj)
        for v in variants(uid):
            tag=uid+v
            a,b=[flatten(doc.find('Model/Components/'+tag)) for doc in docs]
            assert a==b
            subset=[t for t in saved if t['id']==uid and t['variant']==v]
            assert set(a)|set(ref)=={t['property'] for t in subset}
            for t in subset:
                key=t['property']
                assert (t['factory'],t['loaded'])==(ref.get(key,''),a.get(key,''))
                assert (t['equal']=='True')==(key in a and a.get(key)==ref.get(key))
            actual=sorted(links(docs[0],tag))
            assert actual==sorted(tuple(t[k] for k in ('source','output','target','input'))
                                  for t in wiring if t['id']==uid and t['variant']==v)
            if v=='Full':
                assert a==ref and len(a)==int(r['xml_fields'])
                internal=sorted(('cell.'+e.findtext('Item'),e.find('Item').get('Name'),'cell.'+x.text,x.get('Name'))
                                for e in obj.find('Links') for x in e.findall('Connector'))
                assert internal==[e for e in actual if e[0].startswith('cell.')]
                assert len(internal)==int(r['links'])


def test_response():
    reports=analyze()
    for name,header,data in reports+[('Coverage',fields,coverage())]:
        assert rows(out/(name+'.csv'))==[dict(zip(header.split(),['' if x is None else str(x) for x in row]))
                                         for row in data],name
    response,delta,replay=[r[2] for r in reports]
    assert (len(response),len(delta),len(replay))==(288,324,120)
    for uid,hz,mode,a,b,gap,ticks,first,level,pos,neg in delta:
        different=a=='Full' and 'Bypass' in variants(uid)
        assert bool(gap)==bool(ticks)==different
        if not different: assert not level
        if (a,b)==('Sparse','Type'):
            assert pos==neg==(2*hz//1000 if mode=='both' else 0)
    for uid,hz,v,m,gap,level,match in replay:
        assert match==(v!='Full' or 'Bypass' not in variants(uid))
    for hz in rates:
        with np.load(out/f'both-{hz}.npz') as raw:
            for uid in list(names)[1:]:
                for sign,weight in [('Pos',1),('Neg',-1)]:
                    key='.Active'+sign+'Inputs'
                    np.testing.assert_array_equal(raw[uid+'Sparse'+key]-raw[uid+'Type'+key],
                                                  weight*raw['Late.Output'])


if __name__=='__main__':
    test_registration()
    test_response()
    print('Factory and profile coverage passed')
