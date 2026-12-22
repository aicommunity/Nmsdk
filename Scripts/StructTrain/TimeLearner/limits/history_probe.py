"""One predecessor, then two packets without a reset, on ordinary development projects."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.common_temporal_comparison import require
from TimeLearner.limits.protocol import completions,assign,YES
from TimeLearner.limits.plain_project import assemble
from TimeLearner.limits.plain_trial import check_graph,signature
from TimeLearner.limits.transfer_trial import inputs,setup,run,read_trace,report


def cases(fit,stage):
    t = fit['target']
    if stage=='independent':
        for i,dx in [(1,-30),(1,30),(2,-30),(2,30)]:
            shifted=t.copy()
            shifted[i]+=dx
            if min(y-x for x,y in zip(shifted,shifted[1:]))>=40:
                break
        else:
            raise ValueError('no legal history contrast')
        for gap in (0,100,400):
            for label,packet_times in [('center',t),(f't{i+1}_{dx}',shifted)]:
                seq=([420-gap] if gap else [])+[400+v for v in packet_times]
                for silent in (False,True):
                    yield f'lag{gap}_{label}'+('_silent' if silent else ''),seq,1600,silent
        return
    def packet(offset,dx):
        x = [v+offset for v in t]
        x[1] += dx
        return x
    if stage=='pairs':
        for first,last in [(0,-30),(-30,0),(0,0)]:
            yield f'pair{first}_{last}',packet(0,first)+packet(1100,last),2400,False
    else:
        gaps={'start':[0,100,400],'middle':[200],'half':[150],'left':[125],'right':[175]}
        for gap in gaps[stage]:
            for dx in (0,-30):
                seq = ([420-gap] if gap else [])+packet(400,dx)
                for silent in (False,True):
                    yield f'lag{gap}_{dx}'+('_silent' if silent else ''),seq,1600,silent


def quiet(folder):
    for name in ['Model_00.xml','Parameters_00.xml']:
        tree = ET.parse(folder/name)
        tree.find('Model/Components/Neuron/Components/LTZone/Parameters/Threshold').text = '.99'
        tree.write(folder/name,encoding='utf-8')


def measure(args):
    fit,model,root,command,template = setup(args)
    def one(case):
        name,x,n,silent = case
        folder = root/name
        if command:
            assemble(args.source/'project/network',x,folder,template)
            check_graph(folder,model,fit['method'])
            if silent:
                quiet(folder)
            run(command,folder,n/20000,240)
        if silent:
            values,links = signature(folder/'Model_00.xml')
            require(float(values['Model.Neuron.LTZone.Threshold'])==.99,'silent threshold')
            values.pop('Model.Neuron.LTZone.Threshold')
            base,edges = signature(root/name[:-len('_silent')]/'Model_00.xml')
            base.pop('Model.Neuron.LTZone.Threshold')
            require((values,links)==(base,edges),'changed diagnostic')
        else:
            check_graph(folder,model,fit['method'])
        r,v = read_trace(folder,x,n)
        require(not silent or not r['events'],'diagnostic fired')
        c = completions(fit['target'],x,fit['rule'],embedded=True)
        require(c==completions(fit['target'],x,fit['rule'],embedded=False) and
                [i['end'] for i in c]==([520,1620] if n==2400 else [920]),'unexpected quartet')
        ends = [i['end'] for i in c if i['label']==YES]
        result = assign(ends,r['events'])
        end = c[-1]['end']
        label = c[-1]['label']
        high = max(v[end:end+501])
        low = max(max(v[:end]),max(v[end+501:])) if label==YES else max(v)
        seq = lambda s:' '.join(map(str,s))
        return dict(source=fit['name'],case=name,silent=int(silent),ticks=seq(x),ends=seq(ends),
                    events=seq(r['events']),latency=seq([s-e for e,s in result['pairs']]),
                    extra='' if silent else seq(result['extra']),missed='' if silent else seq(result['missed']),
                    stem=seq([i for i,w in r['stem']]),before_first=v[end-501],before_last=v[end-1],
                    theta=fit['threshold'],P=high if silent and label==YES else '',N=low if silent else '',
                    at=r['at'],peak=r['peak'],model=fit['model'],binary=args.binary_sha,recording=r['recording'])
    pairs = list(cases(fit,args.stage))
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        return [r for s in (False,True) for r in pool.map(one,[a for a in pairs if a[3]==s])]


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    inputs(p)
    p.add_argument('--stage',choices=['start','middle','pairs','half','left','right'],default='start')
    args = p.parse_args()
    report(args,measure(args))
