"""Report all admissions, exposed-control errors and paired changes before choosing new targets."""
import argparse
import csv
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.search_fit import decision,read,sha,require,properties
from TimeLearner.limits.search_probe import inspect
from TimeLearner.limits.labelled_reader import verify
from TimeLearner.limits.cycle_size import power
from TimeLearner.limits.areas import table


def rows(spec,arm,modes):
    key=spec['name']+arm
    center=spec['target']
    base=None
    for mode in modes:
        name=key+'-'+mode
        proof=decision(spec,arm,mode)
        require(read(Path(name+'.frozen'))==proof,'proof')
        admitted=proof['state']=='model'
        folder=Path(name)
        row=dict(name=name,target=spec['name'],arm=arm,mode=mode,node=spec['nodes'][arm],
                 shortest=min(b-a for a,b in zip(center,center[1:])),status=proof['state'],admit=int(admitted),
                 solved=0,model=proof.get('model',''),seal=sha(Path(name+'.frozen')))
        if folder.is_dir():
            p=folder/'project'
            u=read(p/'usage.json')
            # First G drill used concurrent fits in a single launcher process.
            # Only elapsed time and physical counts are valid there.
            row.update(wall=u['wall'])
            if not name.startswith('G'):
                row['cpu']=u['cpu']
            if proof['state'] in ('model','gap'):
                f=verify(folder)
                import json
                e=json.loads(properties(p)['PacketEvidence'])
                row.update(physical=f['windows']+e.get('presentations',0),passes=len(e.get('passes',[])),
                           training_margin=f['train']['high']-f['train']['low'],
                           level=f['threshold'],graph=proof.get('graph',''),
                           request=json.dumps(e['request'],sort_keys=True))
        if mode=='h_base':
            base=row
        if 'wall' in row:
            for k in ('cpu','wall','physical'):
                if k in row:
                    row['full_'+k]=row[k]+(base[k] if mode=='h_fixed' else 0)
        if admitted:
            folder=Path('panel-'+name)
            stamp=read(Path(name+'.panel.done'))
            require(stamp['seal']==row['seal'] and stamp['results']==sha(folder/'results.csv'),'probe binding')
            with (folder/'results.csv').open() as source:
                examples=list(csv.DictReader(source,delimiter=';'))
            require(examples[0]['case']=='repeat' and len(examples)==(33 if arm[1]=='E' else 42)
                    and all(x['source']==name and x['graph']==proof['graph'] for x in examples),
                    'wrong panel or graph')
            positives=[x for x in examples[1:] if x['label']=='accept']
            negatives=[x for x in examples[1:] if x['label']=='reject']
            require(len(negatives)==32 and len(positives)==(9 if arm[1]=='T' else 0),'test classes')
            row.update(solved=int(all(int(x['correct']) for x in examples)),repeat=int(examples[0]['correct']),
                       positive=len(positives),missed=sum(1-int(x['correct']) for x in positives),negative=len(negatives),
                       false=sum(int(x['false']) for x in negatives),early=sum(int(x['early']) for x in examples),
                       panel_time=stamp['wall'],one_tick=sum(int(x['d'])==1 for x in examples))
        yield row


def sensitivity():
    for alpha in [.05/4,.05/5]:
        for n in (8,12,16,24,32,48,64,96):
            for up,down in [(.2,0),(.25,.05),(.3,.1)]:
                threshold=next((k/100 for k in range(1,101) if power(n,k/100,0,alpha)>=.8),None)
                yield dict(alpha=alpha,targets=n,better=up,worse=down,power=power(n,up,down,alpha),
                           optimistic_change_at_80_percent=threshold)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    p.add_argument('tasks',type=Path,nargs='+')
    a=p.parse_args()
    a.out.mkdir()
    table(a.out/'assigned.csv',[r for file in a.tasks for t in read(file) for r in rows(*t)])
    table(a.out/'sensitivity.csv',list(sensitivity()))
