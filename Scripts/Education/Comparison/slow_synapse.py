"""Change only synapse selection in a copy of the probed 8 kHz project."""
from pathlib import Path
import sys,shutil
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from projects import read,save
from run import execute

base=Path(sys.argv[1]).resolve()
for rep in (1,2):
    d=base/'midpoint'/str(rep)
    d.mkdir(parents=True)
    for name in ['project.ini','Model_00.xml','Parameters_00.xml','Interface.xml','README.md']:
        p=d/name
        shutil.copyfile(base/'8000'/str(rep+2)/name,p)
        if name in ('Model_00.xml','Parameters_00.xml'):
            tree=read(p)
            for x in tree.iter():
                if x.get('Class')=='NPSynapseBio':
                    x.set('Class','NPulseSynapseMidpoint')
                if x.tag=='SynapseClassName' and x.text=='NPSynapseBio':
                    x.text='NPulseSynapseMidpoint'
            save(p,tree)
    execute(Path(sys.argv[2]).resolve(),d,['-s','-t','0.4','-x'],d/'console.log')
    for p in (d/'StatisticLog').glob('*.txt'):
        if rep==2:assert p.read_bytes()==(base/'midpoint/1/StatisticLog'/p.name).read_bytes()
        if p.name.startswith(('PGenerator.','Slow.')):
            assert np.array_equal(np.loadtxt(p),np.loadtxt(base/'8000/3/StatisticLog'/p.name))
