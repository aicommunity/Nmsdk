"""Frozen physical graphs on development cases. Independent receiver variation and step controls."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import json
import math
from pathlib import Path
import random
import sys
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.common_temporal_comparison import require,digest
from TimeLearner.packet_project_worker import write
from TimeLearner.limits.protocol import classify,YES,NO,score
from TimeLearner.limits.plain_project import assemble,prop
from TimeLearner.limits.plain_trial import check_graph,signature
from TimeLearner.limits.stem_probe import pulses
from TimeLearner.limits.transfer_trial import inputs,setup,run,read_trace,report

# Weakest positive and strongest negative on the previously measured 20 kHz map.
LIMITS = {'g6-D23rc':((273,430),(177,267)), 'g4-A23':((273,430),(273,431)),
          'g7-D23T':((283,420),(406,446)), 'g4-A23T':((263,440),(271,400)),
          'g8-D27Trc':((282,468),(440,480)), 'g4-A27T':((282,468),(242,477))}

PRESENTED = {'p8a-A23Ta1':((283,420),(270,400)),
             'p8a-D23Ta1':((283,420),(243,430))}


def factors(trial,n):
    if trial.startswith('draw'):
        rng = random.Random(20261222+int(trial[4:]))
        values = []
        while len(values)<n:
            x = rng.gauss(1,.01)
            if .96<=x<=1.04:
                values.append(x)
        return values
    return [1.01 if trial=='common' else 1.]*n


def plan(fit,model,trial):
    r = model['request']
    n = 4 if fit['method']=='A' else r.get('tip',r['length'])
    count = 4 if fit['method']=='A' or 'tip' in r or 'middle_contacts' not in r else 3
    x = factors(trial,count+n)
    ratio = int(trial[-1]) if trial.startswith(('step','half')) else 1
    return dict(trial=trial,frequency=20000*ratio,ratio=ratio,resistance=x[:count],
                capacity=[v*(.5 if trial.startswith('half') else 1.) for v in x[count:]],
                threshold=fit['threshold']*{'up':1.005,'down':.995}.get(trial,1.),
                parameter=trial.startswith('step'))


def configure(folder,settings,method,silent):
    ratio = settings['ratio']
    ini = folder/'Project.ini'
    config = ini.read_text()
    for tag in ('DefaultTimeStep','GlobalTimeStep'):
        before = '<'+tag+'>20000</'+tag+'>'
        require(config.count(before)==1,'time step')
        config = config.replace(before,before.replace('20000',str(ratio*20000)))
    if 1000000 % settings['frequency']:
        require('FractionalModelTime' not in config,'unexpected time mode')
        config = config.replace('</GlobalTimeStep>','</GlobalTimeStep>\n\t\t\t<FractionalModelTime>1</FractionalModelTime>')
    ini.write_text(config)
    _,links = signature(folder/'Model_00.xml')
    contacts = sorted(dst for _,_,dst,inp,*_ in links if dst.startswith('Neuron.') and inp=='Input')
    require(len(contacts)==len(settings['resistance']),'wrong contact count')
    changed = {}
    for filename in ['Model_00.xml','Parameters_00.xml']:
        tree = ET.parse(folder/filename)
        nodes = tree.find('Model/Components')
        def change(path,key,multiplier=None,value=None):
            field = nodes.find('/Components/'.join(path.split('.'))+'/Parameters/'+key)
            new = float(field.text)*multiplier if multiplier is not None else value
            field.text = format(new,'.17g')
            changed['Model.'+path+'.'+key]=new
        change('Neuron.LTZone','Threshold',value=.99 if silent else settings['threshold'])
        for contact,v in zip(contacts,settings['resistance']):
            change(contact,'Resistance',v)
        for k,v in enumerate(settings['capacity'],1):
            section = f'Dendrite{k}_1' if method=='A' else f'Dendrite1_{k}'
            change('Neuron.'+section+'.ExcChannel','Capacity',v)
        if settings['parameter'] and method=='A':
            for k in range(1,5):
                for b in (1,2):
                    name = f'Path{k}Delay{b}'
                    delay = nodes.find(name)
                    delay.set('Class','NAxoneDelay')
                    p = delay.find('Parameters')
                    count = int(p.find('RelayCount').text)
                    p.remove(p.find('RelayCount'))
                    duration = count/20000
                    if int(duration*20000)<count:
                        duration = math.nextafter(duration,math.inf)
                    require(int(duration*20000*ratio)==count*ratio,'rounding')
                    prop(p,'DelayTime',format(duration,'.17g'),'d')
        tree.write(folder/filename,encoding='utf-8')
    return changed


def paths(folder,model,ratio,stem):
    counts = model['request'].get('unit_links',[])
    if not counts:
        return []
    with (folder/'Signals/trace.csv').open() as f:
        reader = csv.reader(f)
        ids = [t.split(' [')[-1].rstrip(']') for t in next(reader)]
        data = dict(zip(ids,zip(*[list(map(float,x)) for x in reader])))
    actual = []
    for k,count in enumerate(counts,1):
        v = pulses(data[f'Model.Path{k}Delay2.Output'])
        require(v==[[i+(count+40)*ratio,w] for i,w in stem],'incorrect delay')
        actual.append(v[0][0]-stem[0][0] if v else None)
    return actual


def measure(args):
    fit,model,root,command,template = setup(args)
    keys = ['nominal','up','down','common']+['draw'+str(i) for i in range(1,9)]
    if args.series=='extend':
        keys = ['draw'+str(i) for i in range(9,41)]
    if args.series=='step':
        keys = ['step1','step2']+(['half2'] if fit['method']=='D' else [])
    if args.series=='fine':
        keys = ['step4']+(['half4'] if fit['method']=='D' else [])
    settings = [plan(fit,model,key) for key in keys]
    schedule = root/'schedule.json'
    if command:
        write(schedule,settings)
    require(json.loads(schedule.read_bytes())==settings,'changed plan')
    if getattr(args,'frozen_grid',None):
        summary=json.loads((args.frozen_grid/'summary.json').read_bytes())
        require(summary['model']==fit['model'] and summary['source']==fit['name'] and
                summary['threshold']==fit['threshold'],'different source for sensitivity trials')
        weak,strong=[summary['chosen'][k]['ticks'][1:3] for k in ('weakest_positive','strongest_negative')]
    else:
        weak,strong = (PRESENTED if fit['name'] in PRESENTED else LIMITS)[fit['name']]
    samples = [('P',[20,*weak,520],YES),('N',[20,*strong,520],NO)]
    if args.series in ('step','fine') and fit['target']!=samples[0][1]:
        samples.append(('center',fit['target'],YES))
    def one(case):
        params,(tag,ticks,label),silent = case
        require(classify(fit['target'],ticks,fit['rule'])[1]==label,'label')
        ratio = params['ratio']
        name = params['trial']+'-'+tag+('-silent' if silent else '')
        folder = root/name
        if command:
            assemble(args.source/'project/network',ticks,folder,template)
            check_graph(folder,model,fit['method'])
            changes = configure(folder,params,fit['method'],silent)
            write(folder/'changes.json',changes)
            run(command,folder)
        changes = json.loads((folder/'changes.json').read_bytes())
        values,links = signature(folder/'Model_00.xml')
        require(values==signature(folder/'Parameters_00.xml')[0] and
                all(float(values[k])==v for k,v in changes.items()),'unsaved intervention')
        res,v = read_trace(folder,ticks,1600*ratio,ratio)
        require(not silent or not res['events'],'diagnostic fired')
        shifts = paths(folder,model,ratio,res['stem'])
        row = dict(source=fit['name'],trial=params['trial'],sample=tag,silent=int(silent),ratio=ratio,
                   ticks=' '.join(map(str,ticks)),level=params['threshold'],events=' '.join(map(str,res['events'])),
                   correct='' if silent else score(label,520*ratio,res['events'],latency=500*ratio)['correct'],
                   early=max(v[:520*ratio]),late=max(v[520*ratio:1020*ratio+1]),tail=max(v[1020*ratio+1:]),
                   at=res['at'],stem=' '.join(str(t) for t,w in res['stem']),shifts=' '.join(map(str,shifts)),
                   binary=args.binary_sha,model=fit['model'],graph=digest([values,links]),recording=res['recording'])
        return row
    jobs = [(p,s,b) for p in settings for s in samples for b in
            ([False,True] if args.series in ('step','fine') or p['trial']=='nominal' else [False])]
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        rows = list(pool.map(one,jobs))
    for p in settings:
        for silent in (0,1):
            graphs = {r['graph'] for r in rows if r['trial']==p['trial'] and r['silent']==silent}
            require(len(graphs)<=1,'different graphs')
    return rows


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    inputs(p)
    p.add_argument('--series',choices=['initial','extend','step','fine'],default='initial')
    args = p.parse_args()
    report(args,measure(args))
