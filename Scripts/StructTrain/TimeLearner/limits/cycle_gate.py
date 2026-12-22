"""Admit a graph only against its registered teaching assignment and a separate control copy."""
import argparse
import json
from tempfile import TemporaryDirectory
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.independent import (expected,read,sha,write,require,RULE,controls,identity,
                                           panel as controls_for,fixed)
from TimeLearner.limits.labelled_reader import properties,verify,design
from TimeLearner.limits.plain_trial import check_graph
from TimeLearner.limits.series_test import panel
from TimeLearner.limits.transfer_trial import report,ROOT
from TimeLearner.limits.plain_project import assemble
from TimeLearner.limits.protocol import classify,YES,NO


def contract(s,a,mode,bin_id,base=None):
    if mode.startswith('h_'):
        from TimeLearner.limits.search_fit import contract as search_contract
        return search_contract(s,a,mode,bin_id,base)
    task=expected(s,a)
    task['binary']=bin_id
    if mode not in ('base','previous'):
        require(mode in ('fixed','joint','structure','single') and base is not None,'arm')
        model=properties(base/'project')
        task['baseline']=2
        task['calibration']['continuation']=dict(mode=mode,version=2,
             source=model['PacketCalibration'],model=json.loads(model['PacketModel']),
             scope=2 if mode in ('fixed','joint') else 4,rank=0)
    return task


def freeze(path,s,a,mode,bin_id,base=None):
    job=read(path/'job.json')
    require(job==contract(s,a,mode,bin_id,base),'unregistered teacher')
    d=path/'project'
    u=read(d/'usage.json')
    proof=dict(task=sha(path/'job.json'),usage=sha(d/'usage.json'),node=job['node'],
               arm=mode,target=s['name'],procedure=a,binary=bin_id)
    if base is not None:
        parent=freeze(base,s,a,'h_base' if mode=='h_fixed' else 'base',bin_id)
        require(parent['state']=='model','parent was not admitted')
        proof['origin']=parent['model']
    require(u['task']==proof['task'] and u['node']==job['node'] and u['binary']==bin_id,'usage binding')
    if u['code']=='timeout':
        require(u['wall']>=job['limit'],'unexpected timeout')
        return dict(**proof,state='timeout')
    after=properties(d)
    if after['PacketPhase']=='Failed' and after['PacketError']=='packet_scope_requires_four':
        require(base is not None and a.startswith('D') and u['code']==0 and
                u['initial']==sha(d/'initial.json') and read(d/'initial.json')['IsNeedToTrain']=='1'
                and u['parameters']==sha(d/'Parameters_00.xml') and not u['raw']
                and after['IsNeedToTrain']=='0' and after['PacketWindows']=='0'
                and after['PacketModel']==after['PacketEvidence']=='','inconsistent address failure')
        q=job['calibration']['continuation']['model']['request']
        require('tip' not in q or q.get('middle_contacts')!=1,'unconfirmed address constraint')
        return dict(**proof,state=after['PacketError'],parameters=u['parameters'],windows=0)
    if after['PacketPhase']=='Failed' and after['PacketError'] in (
            'packet_first_contact_unavailable','packet_first_contact_geometry'):
        require(a in ('DE2','DT2') and mode in ('base','previous','h_base') and u['code']==0
                and u['parameters']==sha(d/'Parameters_00.xml') and not u['raw']
                and u['initial']==sha(d/'initial.json') and read(d/'initial.json')['IsNeedToTrain']=='1'
                and after['IsNeedToTrain']=='0' and after['PacketWindows']=='0'
                and after['PacketModel']==after['PacketEvidence']=='','construction failure')
        return dict(**proof,state=after['PacketError'],parameters=u['parameters'],windows=0)
    f=verify(path)
    require(f['target']==s['target'] and f['rule']==RULE[a[1]] and f['binary']==bin_id,'assignment')
    proof.update(parameters=sha(d/'Parameters_00.xml'),signal=f['signal'],windows=f['windows'])
    if not f['success']:
        return dict(**proof,state='gap')
    p=properties(d)
    m=json.loads(p['PacketModel'])
    records=design(job)[0]
    net=d/'network'
    require(f['windows']==3*len(records) and len(m['confirmed_events'])==len(records)
            and p['IsNeedToTrain']=='0' and p['PacketPhase']=='Done'
            and not p['PacketExportError'] and m['threshold']==f['threshold'],'incomplete model')
    template=ROOT/'Bin/Configs/SpikeSamples/StructTrain/Packet25'/('C3-'+f['method'])
    with TemporaryDirectory(dir=path.parent) as tmp:
        probe=Path(tmp)/'ordinary'
        assemble(net,records[0]['ticks'],probe,template)
        graph=check_graph(probe,m,f['method'])
    return dict(**proof,state='model',theta=f['threshold'],model=f['model'],
                graph=graph,
                files={k:sha(net/k) for k in ('connections.json','Parameters_00.xml','Model_00.xml')})


def guard_panel(s,a,packet):
    t=fixed(s['target'])
    require(set(packet)=={'inputs','seed'} and type(packet['seed']) is int,'unexpected evaluation data')
    x=packet['inputs']
    n=32 if a[1]=='E' else 41
    require(len(x)==n and len(set(map(identity,x)))==n,'panel duplicates or size')
    seen=controls(t)|set(map(identity,s['cal']['T']))
    for i,r in enumerate(x):
        require(identity(r) not in seen,'overlap with teaching')
        d,y=classify(t,r,RULE[a[1]])
        require(y==(YES if i>=32 else NO) and
                (2<=d<=10 if i>=32 or (i<16 and a[1]=='E') else
                 30<=d<=40 if i<16 else d>40),'wrong control class')
    return packet


def open_drill(args):
    record=read(args.prior/'sealed'/(args.case+'.json'))
    s,h=record
    a=args.arm
    s['nodes'][a]=args.node
    base=Path('dry')/(args.case+a)
    current=Path('dry')/(args.case+a+'-joint')
    require(sha(args.exe)==args.binary_sha,'binary mismatch')
    dest=args.output
    dest.mkdir()
    lock=freeze(current,s,a,'joint',args.binary_sha,base)
    require(lock['state']=='model','open task must be ready')
    write(dest/'frozen.json',lock)
    pkt=dict(inputs=controls_for(h,a[1]),seed=h['seed'])
    guard_panel(s,a,pkt)
    wrong=[s['target'],s['cal']['T'][0],s['cal']['T'][1],[x+37 for x in s['target']]]
    for row in wrong:
        bad=dict(pkt,inputs=[row]+pkt['inputs'][1:])
        try:
            guard_panel(s,a,bad)
        except ValueError as ex:
            if str(ex)=='overlap with teaching':
                continue
            raise
        raise RuntimeError('leak not detected')
    require(read(dest/'frozen.json')==freeze(current,s,a,'joint',args.binary_sha,base),'changed graph')
    write(dest/'released.json',dict(panel=pkt,lock=sha(dest/'frozen.json')))
    print('rejected four leaks, admitted',current,flush=True)
    opt=argparse.Namespace(source=current,output=dest/'panel',exe=args.exe,
                           loader=args.loader,jobs=args.jobs,binary_sha=args.binary_sha)
    report(opt,panel(opt,pkt['inputs']))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('prior',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('node',type=int)
    p.add_argument('case')
    p.add_argument('arm')
    p.add_argument('binary_sha')
    p.add_argument('--exe',type=Path,required=True)
    p.add_argument('--loader',nargs=2,default=[])
    p.add_argument('--jobs',type=int,default=2)
    open_drill(p.parse_args())
