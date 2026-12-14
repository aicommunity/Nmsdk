"""Compare post-save GUI trace with the corresponding console trace."""
from pathlib import Path
import sys, csv, shutil
from run import signal
from projects import read,groups

grid,gui,screens,log=map(Path,sys.argv[1:])
screens.mkdir(parents=True,exist_ok=True)
with log.open('w',newline='') as file:
    writer=csv.writer(file)
    writer.writerow(['group','cells','same_signals','min_dx_or_dy','save_reload'])
    for group,cases in groups.items():
        folder=gui/group
        src=grid/'8000-1'/group
        actual=read(folder/'Model_00.xml')
        original=read(src/'Model_00.xml')
        positions=[]
        for item in original.find('Model/Components'):
            saved=actual.find('Model/Components/'+item.tag)
            assert saved.get('Class')==item.get('Class')
            pos=tuple(map(float,saved.findtext('Parameters/Coord').split()))
            assert pos==tuple(map(float,item.findtext('Parameters/Coord').split()))
            positions.append(pos)
            for tag in ('Ns','Nd','Nsyn','Mode','Gain','Frequency','PulseLength','Delay','Amplitude'):
                field='Parameters/'+tag
                if item.find(field) is not None:
                    assert float(item.findtext(field))==float(saved.findtext(field)),(group,item.tag,tag)
        separation=min(max(abs(p[0]-q[0]),abs(p[1]-q[1])) for i,p in enumerate(positions) for q in positions[:i])
        assert separation>=6
        names=['PGenerator']+[x[0] for x in cases]
        for name in names:
            baseline=signal(src,name)
            trace=signal(folder,name)
            assert trace[:len(baseline)]==baseline,(group,name)
        for key,image in [('scheme','scheme1'),('watch','watch')]:
            shutil.copyfile(folder/(image+'.png'),screens/f'{group}-{key}.png')
        writer.writerow([group,len(cases),len(names),separation,'ok'])
