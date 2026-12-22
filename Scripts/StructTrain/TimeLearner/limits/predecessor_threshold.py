"""C23: do narrower margins at 7.5 and 5 ms permit a common threshold?"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.transfer_trial import setup,inputs,assemble,read_trace,check_graph,require,run,report
from TimeLearner.limits.check_local_variation import substitute,signature


def experiment(a):
    f,m,root,cmd,template=setup(a)
    require(f['target']==[20,273,430,520] and f['method']=='A' and f['binary']==a.binary_sha,'source')
    # Fixed before the intervention from the previously stored silent recordings.
    cutoffs={'old':None,'mid':(f['measurement']['low']+.05780792413986188)/2,'low':.05692}
    cases={'foil':f['limiter'],'alone':f['target']}
    for gap in (100,150,175):
        cases[str(gap)]=[420-gap]+[400+v for v in f['target']]
    def observe(case):
        key,k=case
        folder=root/(key+'-'+k)
        theta=cutoffs[key]
        with TemporaryDirectory() as tmp:
            initial=folder if cmd else Path(tmp)/'trial'
            assemble(a.source/'project/network',cases[k],initial,template)
            check_graph(initial,m,f['method'])
            old,wires=signature(initial/'Model_00.xml')
            delta=substitute(initial,'','',False,theta)
            changed,links=signature(initial/'Model_00.xml')
            require(links==wires and old.keys()==changed.keys() and
                    {x for x in old if old[x]!=changed[x]}==delta,'uncontrolled intervention')
            if cmd:
                run(cmd,folder)
            require(signature(folder/'Model_00.xml')==(changed,links) and
                    signature(folder/'Parameters_00.xml')[0]==changed,'project changed')
        rec,v=read_trace(folder,cases[k])
        return (key,k),(rec,v)
    with ThreadPoolExecutor(a.jobs) as pool:
        data=dict(pool.map(observe,[(key,k) for key in cutoffs for k in cases]))
    for (key,k),(r,v) in data.items():
        first=min(r['events'],default=len(v))
        _,original=data['old',k]
        require(v[:first]==original[:first],'not identical up to first discharge')
        end=cases[k][-1]
        yield dict(condition=key,case=k,threshold=cutoffs[key] or f['threshold'],ticks=cases[k],
                   model=f['model'],binary=a.binary_sha,recording=r['recording'],events=r['events'],
                   correct=int((not r['events']) if k=='foil' else
                               len(r['events'])==1 and end<=first<=end+500),
                   identical_before=first,stem=r['stem'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    inputs(p)
    a=p.parse_args()
    report(a,experiment(a))
