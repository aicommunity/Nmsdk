"""Negative controls for a query-only physical project. No calibration or model may leak."""
import argparse
from copy import deepcopy
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.active_trial import read,execute,properties,require,sha


def exercise(a):
    spec=read(a.query/'job.json')
    expected={'seen':'presentation_query_seen','repeat':'presentation_query_repeat',
              'label':'presentation_record','empty':'presentation_query_options',
              'calibration':'presentation_classes','exhausted':'presentation_query_limit'}
    template=Path(__file__).resolve().parents[4]/'Bin/Configs/SpikeSamples/StructTrain/Packet25/C3-A'
    base=Path('/media/user/Data' if a.node==17 else '/home/user')/'Nmsdk-TimeLearner-Research'
    for k,error in expected.items():
        job=deepcopy(spec)
        job.update(binary=a.binary,node=a.node,limit=90)
        panel=job['calibration']
        pool=panel['queries']['pool']
        if k=='seen':
            pool[0]=panel['rows'][0]['ticks']
        elif k=='repeat':
            pool[0]=pool[1]
        elif k=='label':
            panel['rows'][0]['label']='unknown'
        elif k=='empty':
            pool.clear()
        elif k=='calibration':
            panel['rows'][-1]['role']='calibration'
        elif k=='exhausted':
            del pool[1:]
        a.folder=a.output/k
        if a.executable:
            require(sha(a.executable)==a.binary,'binary mismatch')
            a.cold=None
            a.presentations=a.export=False
            execute(a,job,base,template)
        d=a.folder/'project'
        p=properties(d)
        usage=read(d/'usage.json')
        require(read(a.folder/'job.json')==job and usage['parameters']==sha(d/'Parameters_00.xml') and
                usage['task']==sha(a.folder/'job.json') and usage['binary']==a.binary and usage['code']==0 and
                not usage['raw'] and p['PacketPhase']=='Failed' and p['PacketError']==error and
                p['IsNeedToTrain']=='0' and not p['PacketModel'] and not p['PacketEvidence'] and
                p['PacketWindows']=='0','bad refusal '+k+' '+p['PacketError'])
        print(k,error)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('node',type=int,choices=[4,11,12,17])
    p.add_argument('query',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('binary')
    p.add_argument('--executable',type=Path)
    a=p.parse_args()
    if a.executable:
        a.output.mkdir()
    exercise(a)
