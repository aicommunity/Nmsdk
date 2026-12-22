"""Counterfactual removal of one real predecessor with a frozen network."""
import argparse
from itertools import islice
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.transfer_trial import inputs,setup,run,read_trace,report
from TimeLearner.limits.plain_project import assemble
from TimeLearner.limits.plain_trial import check_graph
from TimeLearner.limits.check_parameters import read,require
from TimeLearner.limits.protocol import completions,assign,YES


def measure(args):
    fit,model,root,command,template=setup(args)
    source=args.reference
    plan=read(source/'mixed.json')
    ref=read(source/'mixed/whole.json')
    end=ref['actual']['missed'][0]
    n=end+501
    original=[t for t in plan['kept'] if t<n]
    previous=max(t for t in original if t<end-500)
    seq=[t for t in original if t!=previous]
    work=root/'edited'
    require(len(original)==len(seq)+1 and end-500-previous<175,'predecessor test')
    if command:
        assemble(args.source/'project/network',seq,work,template,stream_samples=n)
        check_graph(work,model,fit['method'])
        run(command,work,n/20000,12000)
    graph=check_graph(work,model,fit['method'])
    old=source/'mixed'
    require(graph==check_graph(old,model,fit['method']),'network changed')
    with (work/'Signals/trace.csv').open() as a,(old/'Signals/trace.csv').open() as b:
        pa=list(islice(a,previous+1))
        require(len(pa)==previous+1 and pa==list(islice(b,previous+1)),'prefix mismatch')
    r,_=read_trace(work,seq,n)
    truth=completions(fit['target'],seq,fit['rule'],embedded=False)
    valid=[q['end'] for q in truth if q['label']==YES]
    require(end in valid,'lost target')
    actual=assign(valid,r['events'])
    before=[s for s in ref['events'] if previous<=s<n]
    after=[s for s in r['events'] if previous<=s<n]
    return [dict(seed=plan['seed'],deleted=previous,prefix=previous,end=end,gap=end-500-previous,
                 next_gap=end-500-max(t for t in seq if t<end-500),spikes_before=before,spikes_after=after,
                 recovered=end not in actual['missed'],graph=graph,model=fit['model'],
                 binary=args.binary_sha,recording=r['recording'])]


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    inputs(parser)
    parser.add_argument('--reference',type=Path,required=True)
    args=parser.parse_args()
    report(args,measure(args))
