"""Paired intervention on two active axon segments in a saved ordinary project."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import argparse
import csv
import json
import math
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
from tempfile import TemporaryDirectory
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.replay_stem import source, ROOT, assemble, instrument, runtime, run, read, require, write, sha
from TimeLearner.limits.plain_project import links_from, links_to
from TimeLearner.limits.plain_trial import signature
from TimeLearner.limits.stem_probe import pulses
from TimeLearner.limits.areas import table


def branch(folder, change):
    for name in ['Model_00.xml','Parameters_00.xml']:
        tree = ET.parse(folder/name)
        parts = tree.find('Model/Components')
        root = parts.find('Stem')
        other = deepcopy(root)
        other.tag = 'Second'
        parts.insert(list(parts).index(root)+1,other)
        if change:
            other.find('Components/LTZone/Parameters/Threshold').text = '0.02'
        key = parts.find('Recorder/Parameters/SignalNamesCsv')
        key.text += ',second'
        links = tree.find('Model/Links')
        if links is not None:
            rows = []
            for src,out,dst,inp,i,j in links_from(links):
                if src.startswith('Stem.'):
                    require(dst.startswith('Stem.'),'unexpected stem edge')
                    rows.append((src.replace('Stem.','Second.'),out,dst.replace('Stem.','Second.'),inp,i,j))
                if dst=='Stem':
                    require(src=='DatasetMatrix.Generator1','foreign source')
                    rows.append((src,out,'Second',inp,i,j))
                if src=='Stem' and dst in ('Path1Delay1','Path3Delay1'):
                    src='Second'
                rows.append((src,out,dst,inp,i,j))
            rows.append(('Second','Output','Recorder','Signals','-1','-1'))
            links_to(links,rows)
        tree.write(folder/name,encoding='utf-8')


def signals(folder):
    with (folder/'Signals/trace.csv').open() as f:
        reader = csv.reader(f)
        ids = [t.split(' [')[-1].rstrip(']') for t in next(reader)]
        data = dict(zip(ids,zip(*[list(map(float,row)) for row in reader])))
    require(len(data)==len(ids) and all(len(v)==1600 and all(map(math.isfinite,v)) for v in data.values()),
            'invalid recording')
    return data


def main(args):
    fit,lock,e = source(args.fit,False)
    ref,binding,m = source(Path('models/G05AE3-base'),True)
    require(fit['binary']==ref['binary'],'reference')
    template = ROOT/'Bin/Configs/SpikeSamples/StructTrain/Packet25/C3-A'
    out = args.folder.resolve()
    if args.exe:
        out.mkdir()
    cmd = runtime(args.exe,fit['binary'],out/'runtime',None)
    def trial(i):
        record = out/str(i)
        r = fit['observations'][i]
        with TemporaryDirectory() as tmp:
            initial = record if cmd else Path(tmp)/str(i)
            assemble(Path('models/G05AE3-base/project/network'), r['ticks'], initial, template)
            instrument(initial,e['request'])
            branch(initial,args.change)
            before,edges = signature(initial/'Model_00.xml')
            require(before==signature(initial/'Parameters_00.xml')[0],'parameter file')
            spec = dict(graph=sha(initial/'Model_00.xml'),params=sha(initial/'Parameters_00.xml'),
                        reference=binding['model'],source=lock['signal'],input=r['ticks'],change=args.change)
            if cmd:
                (record/'origin.json').rename(record/'template.json')
                write(record/'origin.json',spec)
                run(cmd,record)
            require(read(record/'origin.json')==spec and signature(record/'Model_00.xml')==(before,edges)
                    and signature(record/'Parameters_00.xml')[0]==before,'changed wiring')
        data = signals(record)
        common = data['Model.Stem.Output']
        second = data['Model.Second.Output']
        times = pulses(data['Model.DatasetMatrix.Generator1.Output'])
        require(times==[[t,20] for t in r['ticks']] and len(pulses(common))==len(pulses(second))==4,
                'different events')
        require(not any(data['Model.Neuron.Output']) and
                data['Model.Neuron.Output']==data['Model.Follower.Dendrite1_1.ExcSynapse1.OutInCopy'],
                'discharge in suppressed mode')
        q=e['request']
        control = signals(Path('ax26/thresholdAll')/args.fit.name/('row'+str(i)))
        require((control['Model.Stem.Output'] if args.change else common)==second,'second stem')
        arrivals = []
        for j,count in enumerate(q['unit_links'],1):
            t = pulses(data[f'Model.Path{j}Delay2.Output'])
            x = pulses(second if j in (1,3) else common)
            require(t==[[a+count+40,b] for a,b in x],'path or width')
            arrivals.append(t[j-1][0])
        v = data['Model.Neuron.LTZone.OutputPotential']
        if not args.change:
            from TimeLearner.limits.labelled_reader import HEADER, SAMPLE, N
            import gzip
            raw, = (args.fit/'project/raw').glob('*.raw.gz')
            evidence = gzip.decompress(raw.read_bytes()).split(b'\n',1)[1]
            pos=i*(HEADER.size+N*SAMPLE.size)+HEADER.size
            old = [row[3] for row in SAMPLE.iter_unpack(evidence[pos:pos+N*SAMPLE.size])]
            require(max(abs(a-b) for a,b in zip(v,old))<1e-12,'duplicate stem changed potential')
        else:
            same = signals(args.parent/str(i))
            require(same['Model.Stem.Output']==common,'common stem changed')
        return dict(i=i,role=r['role'],label=r['label'],ticks=r['ticks'],first=pulses(common),
                    second=pulses(second),arrivals=arrivals,early=max(v[:520]),late=max(v[520:1021]),
                    tail=max(v[1021:]),recording=sha(record/'Signals/trace.csv'),model=spec['graph'])
    with ThreadPoolExecutor(args.jobs) as pool:
        rows=list(pool.map(trial,range(len(fit['observations']))))
    table(args.table,rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fit',type=Path)
    parser.add_argument('folder',type=Path)
    parser.add_argument('table',type=Path)
    parser.add_argument('--parent',type=Path)
    parser.add_argument('--change',action='store_true')
    parser.add_argument('--exe',type=Path)
    parser.add_argument('--jobs',type=int,default=3)
    a=parser.parse_args()
    require(bool(a.parent)==a.change,'need identical branch control')
    main(a)
