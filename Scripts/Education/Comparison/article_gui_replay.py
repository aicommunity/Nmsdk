"""Replay all article samples at their saved rate before and after three Qt saves."""
from campaign import csv,sys,np,exe,table,Path,root
import shutil
from buffered import capture
from check_descriptions import samples,verify
from collections import defaultdict
import hashlib

gui,base=map(Path,sys.argv[1:])
archive=defaultdict(list)
with (root.parent/'CSNM-2022/traces.csv').open(encoding='utf-8-sig') as f:
    for r in csv.DictReader(f):
        if r['step_us']=='125':
            archive[r['group'],r['cell']].append([float(r['interval_start_ms']),int(r['input']),
                float(r['end_mV'])/1000,int(r['spike']),float(r['spike_time_ms'] or 0)])
assert len(archive)==36
rows=[]
for src in sorted((samples/'Article2022').glob('Fig*')):
    group=src.name
    cells={name:np.array(v) for (g,name),v in archive.items() if g==group}
    assert cells
    steps=3200 if group=='Fig5' else 1600
    for cycle in range(4):
        source=gui/str(cycle)/group if cycle else src
        if cycle: verify(src,source)
        d=base/group/str(cycle)
        d.mkdir(parents=True)
        for name in ['Model_00.xml','Parameters_00.xml','Interface.xml','README.md','project.ini']:
            shutil.copyfile(source/name,d/name)
        data=capture(exe,d,steps,in_memory=True)
        if cycle==0: baseline=data
        assert data.keys()==baseline.keys()
        for k,x in data.items():assert np.array_equal(x,baseline[k]),(group,cycle,k)
        pulse=data['PGenerator.Output'][:,0]
        for name,old in cells.items():
            value,flag,offset=data[name+'.Output'].T
            assert np.array_equal(old[:,0],np.arange(steps)/8)
            assert np.array_equal(pulse,old[:,1]) and np.array_equal(flag,old[:,3]),(group,name)
            delta=max(abs(value-old[:,2]))
            time_error=max(abs(np.where(flag,old[:,0]+offset*1000,0)-old[:,4]))
            assert delta<1e-12 and time_error<1e-8,(group,name,delta,time_error)
            sha=hashlib.sha256(np.column_stack([pulse,value,flag,offset]).tobytes()).hexdigest()
            rows.append([group,name,cycle,steps,int(sum(flag)),delta,time_error,sha])
        print(group,cycle,flush=True)
assert len(rows)==144
table('Results/Article-GUI-Replay','project cell cycle samples events max_error_au max_event_error_ms numeric_sha256',rows)
