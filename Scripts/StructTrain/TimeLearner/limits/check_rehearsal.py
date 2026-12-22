"""Reproduce the two open admissions and try deliberately contaminated test panels."""
from argparse import Namespace
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.cycle_gate import freeze,guard_panel,read,sha,panel,report,require
from TimeLearner.limits.cycle_allocate import CURRENT,prior
from TimeLearner.limits.areas import table
from TimeLearner.limits.cycle_size import estimate


def audit(root,out):
    history=root/'protocol9'
    old,t=prior(history)
    rows=[]
    for node,k,a in [(17,'L09','DT3'),(12,'L20','AT3')]:
        local=root/f'n{node}'
        s,h=read(history/'sealed'/(k+'.json'))
        s['nodes'][a]=node
        p=local/'dry'/(k+a)
        child=p.with_name(p.name+'-joint')
        where=local/'gate19b'
        lock=read(where/'frozen.json')
        require(lock==freeze(child,s,a,'joint',CURRENT,p),'changed frozen model')
        r=read(where/'released.json')
        pkt=guard_panel(s,a,r['panel'])
        require(r['lock']==sha(where/'frozen.json') and
                pkt==read(history/'sealed'/(k+a+'.closed')),'open test source')
        for q in [s['target'],*s['cal']['T'],[x+37 for x in s['target']]]:
            try:
                guard_panel(s,a,dict(pkt,inputs=[q]+pkt['inputs'][1:]))
            except ValueError as ex:
                if str(ex)=='overlap with teaching':
                    continue
                raise
            raise RuntimeError('overlap not rejected')
        opt=Namespace(source=child,output=where/'panel',exe=None,binary_sha=CURRENT,
                      loader=[],jobs=1)
        records=panel(opt,pkt['inputs'])
        report(opt,records)
        require(len(records)==42,'panel size')
        rows.extend(records)
    out.mkdir()
    table(out/'drill.csv',rows)
    estimate(root/'conditions.csv',root/'learning.csv',out/'sample')
    for f in (out/'sample').glob('*.csv'):
        f.rename(out/f.name)
    print('pilot inputs',len(rows),'prior',len(old),'targets',len(t))


if __name__=='__main__':
    audit(*map(Path,sys.argv[1:]))
