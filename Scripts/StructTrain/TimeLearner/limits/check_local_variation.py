"""Open, fixed-threshold controls on four learned circuits and two C27 prefixes."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.transfer_trial import assemble,check_graph,read_trace,run,setup,require
from TimeLearner.limits.plain_trial import signature
from TimeLearner.limits.cycle_allocate import CURRENT
from TimeLearner.limits.protocol import classify,score,YES,NO
from TimeLearner.limits.areas import table


def substitute(folder,section,trial,quiet,theta=None):
    changes={}
    if theta is not None:
        changes['Neuron.LTZone.Threshold']=('=',theta)
    if quiet:
        changes['Neuron.LTZone.Threshold']=('=',.99)
    if trial in ('R','C'):
        field='ExcChannel.Capacity' if trial=='C' else 'ExcSynapse1.Resistance'
        for part in ('Dendrite1_85','Dendrite1_126'):
            changes['Neuron.'+part+'.'+field]=('*',.99)
    if trial in ('Cup','Cdown','Rdown'):
        key='ExcChannel.Capacity' if trial[0]=='C' else 'ExcSynapse1.Resistance'
        changes['Neuron.'+section+'.'+key]=('*',1.001 if trial=='Cup' else .999)
    for name in ['Model_00.xml','Parameters_00.xml']:
        path=folder/name
        tree=ET.parse(path)
        root=tree.find('Model/Components')
        for field,(op,v) in changes.items():
            tokens=field.split('.')
            node=root.find('/Components/'.join(tokens[:-1])+'/Parameters/'+tokens[-1])
            node.text=format(float(node.text)*v if op=='*' else v,'.17g')
        tree.write(path,encoding='utf-8')
    return {'Model.'+k for k in changes}


def signals(args,source,experiments,levels=None,work=None):
    src=Path('models')/source
    conf=argparse.Namespace(source=src,output=work or Path('diagnosis' if levels else 'runs')/source,binary_sha=CURRENT,
                            exe=args.exe,loader=args.loader)
    fit,model,out,cmd,template=setup(conf)
    section='Dendrite1_1' if fit['method']=='A' else 'Dendrite1_85'
    def record(case):
        trial,label,ticks,quiet=case
        folder=out/(trial+'-'+label+('-measure' if quiet else ''))
        with TemporaryDirectory() as temp:
            initial=folder if cmd else Path(temp)/'draft'
            assemble(src/'project/network',ticks,initial,template)
            check_graph(initial,model,fit['method'])
            old,wires=signature(initial/'Model_00.xml')
            changes=substitute(initial,section,trial.split("_")[0],quiet,levels[trial] if levels else None)
            expected,connections=signature(initial/'Model_00.xml')
            require(wires==connections and old.keys()==expected.keys() and
                    {k for k in old if old[k]!=expected[k]}==changes,'uncontrolled intervention')
            if cmd:
                run(cmd,folder)
            saved,links=signature(folder/'Model_00.xml')
            require(links==wires and saved==expected==signature(folder/'Parameters_00.xml')[0],
                    'configuration not retained')
            result,v=read_trace(folder,ticks)
            require(not (quiet and result['events']),'diagnostic threshold')
            return (trial,label,quiet),(folder,result,v,fit)
    with ThreadPoolExecutor(args.jobs) as pool:
        return dict(pool.map(record,experiments))


def drift(args,src):
    ax=src.startswith('A')
    pos=[20,273,430,520] if ax else [20,192,480,520]
    neg=[20,273,431,520] if ax else [20,149,469,520]
    trials=('native','Cdown','Cup','Rdown')
    pairs=[('P',pos),('N',neg)]
    observations=signals(args,src,[(t,x,y,b) for t in trials for x,y in pairs for b in (False,True)])
    for t in trials:
        low=0.
        row=dict(model=src,trial=t,address='Dendrite1_1' if ax else 'Dendrite1_85',binary=CURRENT)
        for tag,ticks in pairs:
            folder,r,v,f=observations[t,tag,False]
            _,u,y,_=observations[t,tag,True]
            level=f['threshold']
            limit=next((i for i,q in enumerate(y) if q>=level),len(y))
            events=r['events']
            require((events[0] if events else len(y))==limit and y[:limit]==v[:limit],
                    'first crossing or prior dynamics')
            label=classify(f['target'],ticks,f['rule'])[1]
            require(label==(YES if tag=='P' else NO),'input class')
            if tag=='P':
                low=max(y[:520])
                high=max(y[520:1021])
            else:
                low=max(low,max(y))
            row.update({tag+'_events':events,tag+'_correct':int(score(label,520,events)['correct']),
                        tag+'_trace':r['recording'],tag+'_quiet':u['recording']})
        yield dict(row,theta=level,low=low,high=high,margin_ppm=min(level-low,high-level)/level*1e6,
                   model_hash=f['model'])


def completion(args):
    with gzip.open('peaks.gz','rt') as data:
        i,j=next((int(i),int(j)) for i,j,x,*_ in map(str.split,data)
                 if float(x)>=.11718126440867649 and max(abs(int(i)-272),abs(int(j)-478))>=30)
    prefixes=[('target',[20,272,478]),('foil',[20,i,j])]
    choices=[('normal',[520]),('absent',[]),('late',[560])]
    traces=signals(args,'D27',[(name,key,prefix+end,False) for key,prefix in prefixes for name,end in choices])
    for key,prefix in prefixes:
        start=None
        for name,end in choices:
            path,r,v,f=traces[name,key,False]
            require(f['target']==[20,272,478,520] and f['threshold']==.11718126440867649,'different model')
            before=(path/'Signals/trace.csv').read_bytes().splitlines()[:521]
            if start is None:
                start=before
            require(before==start,'different past')
            yield dict(prefix=key,input=prefix+end,completion=name,events=r['events'],
                       before_520=[t for t in r['events'] if t<520],identical_before=520,
                       recording=r['recording'],theta=f['threshold'],model_hash=f['model'],binary=CURRENT)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--exe',type=Path)
    p.add_argument('--jobs',type=int,default=1)
    p.add_argument('--loader',nargs=2)
    p.add_argument('--part',choices=('V','E','all'),default='all')
    p.add_argument('destination',type=Path)
    a=p.parse_args()
    a.destination.mkdir(exist_ok=True)
    if a.exe:
        Path('runs').mkdir(exist_ok=True)
    if a.part in ('E','all'):
        table(a.destination/'prefix.csv',list(completion(a)))
    if a.part in ('V','all'):
        saved=[]
        for src in ('A23','A23C','L09DT3-single40','L09DT3-joint20'):
            saved.extend(drift(a,src))
            print('checked',src,flush=True)
        table(a.destination/'variation.csv',saved)
