"""Excite each physical contact separately, then all at once, in plain projects."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import sys
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.fork_probe import curve,patch,signature,node
from TimeLearner.limits.plain_project import assemble,links_from,links_to
from TimeLearner.limits.transfer_trial import setup,inputs,read_trace,run
from TimeLearner.limits.independent import read,write,require


def trial(args):
    fit,model,root,command,template=setup(args)
    req=model['request']
    require(fit['method']=='D' and 'topology' not in req,'need the original single chain')
    depths=[1,req['site'],req['length'],req['tip']]
    contacts={node(i)+'.ExcSynapse1':i for i in depths}
    ticks=[20]

    def one(spec):
        mode,join,index=spec
        chosen=depths if index==4 else [depths[index]]
        folder=root/(mode+'-'+str(index))
        if command:
            assemble(args.source/'project/network',ticks,folder,template)
            patch(folder,req['site'],join,'manual' if mode=='chain' else 'fork',.99)
            filename=folder/'Model_00.xml'
            tree=ET.parse(filename)
            links=tree.getroot().find('Model/Links')
            edges=[e for e in links_from(links) if e[2] not in contacts or contacts[e[2]] in chosen]
            links_to(links,edges)
            tree.write(filename,encoding='utf-8')
            before=signature(folder)
            run(command,folder)
            require(signature(folder)==before,'order or connectivity changed')
        graph=signature(folder)
        driven=sorted(contacts[d] for a,b,d,c,*_ in graph['links']
                      if a=='DatasetMatrix.Generator1' and c=='Input')
        require(driven==chosen and graph['threshold']==.99,'wrong active contacts')
        row,v=read_trace(folder,ticks)
        expected=curve(ticks,req,req['site'],join,mode!='chain',chosen)
        error=max(abs(x-y) for x,y in zip(v,expected))
        require(not row['events'] and error<1e-10,'path response '+folder.name+' '+str(error))
        return dict(**row,error=error,mode=mode,contacts=chosen,delay=row['at']-ticks[0]),v

    rows=[]
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for mode,join in [('chain',1),('fork',1),('soma',0)]:
            data=list(pool.map(one,[(mode,join,i) for i in range(5)]))
            total=[sum(t) for t in zip(*(v for r,v in data[:4]))]
            # Synapse load changes when an input is disconnected. This
            # residual is not an estimate of a causal weight at fixed load.
            data[4][0]['superposition_error']=max(abs(t-x) for t,x in zip(total,data[4][1]))
            rows.extend(r for r,v in data)
            print(mode,[(r['delay'],r['peak']) for r,v in data],data[4][0]['superposition_error'],flush=True)
    if command:
        write(root/'results.json',rows)
    require(rows==read(root/'results.json'),'different path measurements')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    inputs(p)
    trial(p.parse_args())
