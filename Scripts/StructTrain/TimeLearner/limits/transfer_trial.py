"""Paired open development experiments. Replay archived recordings without retraining."""
from concurrent.futures import ThreadPoolExecutor
import csv
import json
import math
from pathlib import Path
import shutil
import subprocess
from TimeLearner.common_temporal_comparison import require
from TimeLearner.packet_project_worker import sha, write, properties
from TimeLearner.limits.labelled_reader import verify
from TimeLearner.limits.plain_project import assemble
from TimeLearner.limits.plain_trial import check_graph
from TimeLearner.limits.stem_probe import pulses, ROOT


def read_trace(folder,ticks,n=1600,ratio=1):
    path = folder/'Signals/trace.csv'
    with path.open() as f:
        reader = csv.reader(f)
        ids = [t.split(' [')[-1].rstrip(']') for t in next(reader)]
        data = {x:[] for x in ids}
        for row in reader:
            require(len(row)==len(ids),'missing channel')
            for key,number in zip(ids,row):
                data[key].append(float(number))
    require(len(data)==len(ids) and all(len(y)==n and all(map(math.isfinite,y)) for y in data.values())
            and all(abs(t-k/(20000*ratio))<2e-10 for k,t in enumerate(data['model_time'])),'samples')
    actual = pulses(data['Model.DatasetMatrix.Generator1.Output'])
    require(actual==[[i*ratio,20*ratio] for i in ticks],f'wrong physical input {actual[:8]}')
    output = data['Model.Neuron.Output']
    require(output==data['Model.Follower.Dendrite1_1.ExcSynapse1.OutInCopy'],'delivered')
    v = data['Model.Neuron.LTZone.OutputPotential']
    return dict(events=[k for k,w in pulses(output)],peak=max(v),at=v.index(max(v)),
                stem=pulses(data.get('Model.Stem.Output',[])),recording=sha(path)),v


def runtime(exe,expected,dest,loader):
    if not exe:
        return None
    require(sha(exe)==expected,'wrong executable')
    dest.mkdir()
    program = dest/'NeuroModelerConsole'
    shutil.copy2(exe,program)
    shutil.copy2(exe.with_suffix('.ini'),program.with_suffix('.ini'))
    return [loader[0],'--library-path',loader[1],program] if loader else [program]


def run(command,folder,duration=.08,limit=240):
    with (folder/'console.log').open('xb') as log:
        subprocess.run([*command,'--config',folder/'Project.ini','--start-calc',
                        '--calc-time',str(duration),'--save-project','--exit-after-calc'],
                       cwd=folder,stdout=log,stderr=subprocess.STDOUT,timeout=limit,check=True)
    require(b'Project saved' in (folder/'console.log').read_bytes(),'project not saved')


def inputs(parser):
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('binary_sha')
    parser.add_argument('--exe',type=Path)
    parser.add_argument('--loader',nargs=2)
    parser.add_argument('--jobs',type=int,default=1)


def setup(args):
    source = args.source.resolve()
    root = args.output.resolve()
    fit = verify(source)
    model = json.loads(properties(source/'project')['PacketModel'])
    require(fit['success'] and fit['model']==model['sha256'],'missing trained model')
    template = ROOT/'Bin/Configs/SpikeSamples/StructTrain/Packet25'/('C3-'+fit['method'])
    if args.exe:
        root.mkdir()
    command = runtime(args.exe,args.binary_sha,root/'runtime',args.loader)
    return fit,model,root,command,template


def plain(args,examples):
    fit,model,root,command,template = setup(args)
    cases = list(examples(fit))
    require(len(set(name for name,t in cases))==len(cases),'duplicate trial')
    def one(case):
        name,ticks = case
        folder = root/name
        if command:
            assemble(args.source/'project/network',ticks,folder,template)
            before = check_graph(folder,model,fit['method'])
            run(command,folder)
            require(before==check_graph(folder,model,fit['method']),'saved graph changed')
        measured,v = read_trace(folder,ticks)
        result = dict(graph=check_graph(folder,model,fit['method']),model=model['sha256'],
                      ticks=ticks,training=fit['binary'],binary=args.binary_sha,
                      threshold=model['threshold'],**measured)
        path = folder/'result.json'
        if command:
            write(path,result)
        else:
            require(result==json.loads(path.read_bytes()),'changed trial')
        return name,result,v
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        rows = list(pool.map(one,cases))
    require(len({result['graph'] for name,result,v in rows})==1,'graph changed')
    return fit,{name:(res,v) for name,res,v in rows}


def report(args,rows,filename='results.csv'):
    rows = list(rows)
    path = args.output/filename
    import io
    buf = io.StringIO()
    writer = csv.DictWriter(buf,list(rows[0]),delimiter=';',lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    if args.exe:
        path.write_bytes(buf.getvalue().encode())
    else:
        require(path.read_bytes()==buf.getvalue().encode(),'replay differences')
    print(buf.getvalue(),end='')
