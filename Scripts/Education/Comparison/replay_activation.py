"""Positive controls for the five constant chart signals in the Qt replay."""
from campaign import read,save,exe,table,root,Path,sys,np
from buffered import capture
import shutil,hashlib
from campaign import xml

source,base=map(Path,sys.argv[1:])
folder='Results/GUI-Replay/Activation'
out=root/folder
out.mkdir(parents=True,exist_ok=True)
rows=[]
for project,uid,threshold in [('SingleComparison','Single','-0.055'),('SlowComparison','Slow','0.0117'),('N02Pace',None,None),('SingleZero','Single','-0.055')]:
    sample='SingleComparison' if project=='SingleZero' else project
    with np.load(out.parent/(sample+'.npz')) as archive:
        original=dict(archive)
    keys=['N'+uid+'.LTZone.Output',uid+'.Signal'] if uid else ['PGenerator.Output']
    assert all(not original[k].any() for k in keys)
    for cycle in range(4):
        src=source/sample/str(cycle)
        with np.load(src/'observed.npz') as data:
            assert all(np.array_equal(v,data[k]) for k,v in original.items())
        d=base/project/str(cycle)
        d.mkdir(parents=True)
        for f in ['project.ini','Interface.xml','README.md','Model_00.xml','Parameters_00.xml']:
            shutil.copyfile(src/f,d/f)
        for f in ['Model_00.xml','Parameters_00.xml']:
            t=read(d/f)
            m=t.find('Model/Components')
            if uid:
                mode=m.find(uid+'/Parameters/Mode')
                limit=m.find('N'+uid+'/Components/LTZone/Parameters/Threshold')
                assert int(mode.text)==1 and float(limit.text)==2
                assert float(m.findtext(uid+'/Parameters/ThresholdOn',threshold))==float(threshold)
                mode.text='0'
                limit.text=threshold
                if project=='SingleZero':
                    params=m.find(uid+'/Parameters')
                    zero=params.find('ZeroInitialChannels')
                    if zero is None:
                        zero=xml.SubElement(params,'ZeroInitialChannels',Type='bool',PType='257',IoType='17')
                    else:assert zero.text in ('0','false')
                    zero.text='1'
            else:
                delay=m.find('PGenerator/Parameters/Delay')
                assert float(delay.text)==10.5
                delay.text='0.5'
            save(d/f,t)
        raw=capture(exe,d,len(original['PGenerator.Output']),in_memory=True)
        signals={k:raw[k] for k in original}
        if cycle==0:
            baseline=signals
            np.savez_compressed(out/(project+'.npz'),**signals)
        for k,v in signals.items():
            assert np.array_equal(v,baseline[k]),(project,cycle,k)
        if uid:assert np.array_equal(signals['PGenerator.Output'],original['PGenerator.Output'])
        else:
            assert all(np.array_equal(v[:4000],original[k][:4000]) for k,v in signals.items())
        if project=='SingleZero':
            with np.load(out/'SingleComparison.npz') as control:
                for k in signals:
                    if k.startswith('NSingle.'):assert np.array_equal(control[k],signals[k])
                assert control['Single.Signal'][0,0]==0 and signals['Single.Signal'][0,0]==1
        for k in keys:
            v=signals[k][:,0]
            rises=np.flatnonzero(np.diff(v,prepend=0)>.5)
            falls=np.flatnonzero(np.diff(v,prepend=0)<-.5)
            assert len(rises) and len(falls) and rises[0]<falls[0],(project,k,v.min(),v.max())
            if not uid:assert list(rises)==[4000] and list(falls)==[4008]
            rows.append([project,cycle,k,len(rises),len(falls),rises[0],falls[0],hashlib.sha256(v.tobytes()).hexdigest()])
            if cycle==0:print(rows[-1][:-1],flush=True)
table(folder+'/Transitions','project cycle signal rises falls first_on_tick first_off_tick sha256',rows)
