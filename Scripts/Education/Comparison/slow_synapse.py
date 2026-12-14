"""Test the midpoint synapse alone or together with the linear-drive LT zone."""
from pathlib import Path
import sys,shutil
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from projects import read,save
from run import execute


def run(hz,target,rep,linear=False):
    d=target/str(rep)
    d.mkdir(parents=True)
    for name in ['project.ini','Model_00.xml','Parameters_00.xml','Interface.xml','README.md']:
        p=d/name
        shutil.copyfile(base/str(hz)/str(rep+2)/name,p)
        if name in ('Model_00.xml','Parameters_00.xml'):
            tree=read(p)
            for x in tree.iter():
                if x.get('Class')=='NPSynapseBio':
                    x.set('Class','NPulseSynapseMidpoint')
                if x.tag=='SynapseClassName' and x.text=='NPSynapseBio':
                    x.text='NPulseSynapseMidpoint'
            if linear:
                neuron=tree.find('Model/Components/NSlow')
                neuron.find('Parameters/LTZoneClassName').text='NPulseLTZoneMidpoint'
                zone=neuron.find('Components/LTZone')
                zone.set('Class','NPulseLTZoneMidpoint')
                params=zone.find('Parameters')
                for key in ('UseSpikeStabilizer','UseLTZIntegtation'):
                    if params.find(key) is not None:
                        params.remove(params.find(key))
                assert float(params.findtext('Threshold'))==2 and float(params.findtext('TimeConstant'))==.005
            save(p,tree)
    execute(args.console.resolve(),d,['-s','-t','0.4','-x'],d/'console.log')
    for p in (d/'StatisticLog').glob('*.txt'):
        if rep==2:assert p.read_bytes()==(target/'1/StatisticLog'/p.name).read_bytes()
        if p.name.startswith(('PGenerator.','Slow.')):
            assert np.array_equal(np.loadtxt(p),np.loadtxt(base/str(hz)/'3/StatisticLog'/p.name))

    assert len(list((d/'StatisticLog').glob('*.txt')))==9
    print(hz,rep,flush=True)


import argparse
parser=argparse.ArgumentParser()
parser.add_argument('folder',type=Path)
parser.add_argument('console',type=Path)
parser.add_argument('--linear',action='store_true')
parser.add_argument('--rates',nargs='+',type=int,choices=[2000,4000,8000,16000,32000],
                    default=[2000,4000,8000,16000,32000])
args=parser.parse_args()
base=args.folder.resolve()
key='linear' if args.linear else 'midpoint'
for hz in args.rates:
    target=base/(key if hz==8000 else f'{key}-{hz}')
    for rep in (1,2):
        run(hz,target,rep,args.linear)
