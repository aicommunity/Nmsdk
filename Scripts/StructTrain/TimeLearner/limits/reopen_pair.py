"""Two cold process starts on each exported ordinary network. No input replacement between starts."""
from pathlib import Path
import argparse
import json
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.transfer_trial import setup,inputs,read_trace,run
from TimeLearner.limits.independent import read,write,require
from TimeLearner.limits.plain_project import assemble
from TimeLearner.limits.plain_trial import check_graph
from TimeLearner.limits.labelled_reader import design
from TimeLearner.limits.protocol import YES,NO


def trial(args):
    fit,model,root,command,template=setup(args)
    require(fit['binary']==args.binary_sha,'build mismatch')
    rows,_=design(read(args.source/'job.json'))
    def check(label):
        ticks=next(row['ticks'] for row in rows if row['label']==label)
        previous=None
        for attempt in range(2):
            folder=root/(label+str(attempt))
            if command:
                if attempt:
                    folder.mkdir()
                    for name in ['Project.ini','Model_00.xml','Parameters_00.xml','Interface.xml']:
                        shutil.copyfile(root/(label+'0')/name,folder/name)
                else:
                    assemble(args.source/'project/network',ticks,folder,template)
                initial=check_graph(folder,model,fit['method'])
                require(not (folder/'Signals/trace.csv').exists(),'stale trace')
                run(command,folder)
            graph=check_graph(folder,model,fit['method'])
            result,_=read_trace(folder,ticks)
            require((len(result['events'])==1 and 520<=result['events'][0]<=1020)
                    if label==YES else not result['events'],'wrong response')
            result.update(graph=graph,model=fit['model'],ticks=ticks)
            if command:
                require(initial==graph,'changed graph')
                write(folder/'result.json',result)
            require(result==read(folder/'result.json') and (attempt==0 or previous==result),
                    'changed results after cold restart')
            previous=result
        print(fit['name'],label,ticks,result['events'],result['recording'][:12],flush=True)

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        list(pool.map(check,[YES,NO]))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    inputs(p)
    trial(p.parse_args())
