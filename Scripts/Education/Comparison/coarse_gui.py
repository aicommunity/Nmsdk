"""Round-trip the standalone IaF example and check the recorded response."""
import os,shutil,sys
from native import samples,read,execute
from check_descriptions import verify
from coarse_native import exe,table,prefix,out,np,Path,capture,digest
from campaign import load

def inspect(d):
    for name in ['Model_00.xml','Parameters_00.xml']:
        cell=read(d/name).find('Model/Components/NIaF')
        soma=cell.find('Components/Soma1')
        syn=soma.find('Components/ExcSynapse1')
        channel=soma.find('Components/ExcChannel')
        zone=cell.find('Components/LTZone')
        for component,kind in [(channel,'NPulseChannelIaFGrid'),(syn,'NPulseSynapseMidpoint'),(zone,'NPulseLTZoneIaFGrid')]:
            assert component.get('Class')==kind
        for node,values in [(channel,dict(SpikeThreshold=-.055,VReset=-.1,TauM=.01,Cm=250e-12,EL=-.07)),
                             (syn,dict(SecretionTC=.001,DissociationTC=.005,Resistance=2e7)),
                             (zone,dict(Threshold=-.055,ThresholdOff=-.1))]:
            for key,v in values.items():assert float(node.findtext('Parameters/'+key).replace(',','.'))==v
        assert channel.findtext('Parameters/UseMidpointCurrent') in ('true','1')

def test(base):
    src=samples/'ModelComparison/IaFMidpoint'
    d=base/'project'
    shutil.copytree(src,d)
    gui=exe.with_name('NeuroModeler.exe')
    inspect(d)
    records=[]
    for i in range(1,4):
        execute(exe,d,['-s','-t','0.001','-S','-x'],d/f'cycle{i}.log')
        inspect(d)
        records.append([i,digest(exe),digest(d/'Model_00.xml'),digest(d/'Parameters_00.xml')])
    env=dict(os.environ,QT_QPA_PLATFORM='offscreen',QT_QPA_FONTDIR=str(exe.parent/'lib/fonts'),NMSDK_EDUCATION_CAPTURE=str(d))
    execute(gui,d,[],d/'save.log',dict(env,NMSDK_EDUCATION_SAVE_COPY='1',NMSDK_EDUCATION_DESCRIPTION='1'))
    inspect(d)
    verify(src,d)
    records.append(['gui',digest(gui),digest(d/'Model_00.xml'),digest(d/'Parameters_00.xml')])
    execute(gui,d,['-s'],d/'reopen.log',env)
    inspect(d)
    assert b'<MaxCalculationModelTime>0.4' in (d/'project.ini').read_bytes()
    for i,p in enumerate((src,d)):
        copy=base/f'capture{i}'
        copy.mkdir()
        for filename in ('Model_00.xml','Parameters_00.xml','project.ini','Interface.xml'):shutil.copyfile(p/filename,copy/filename)
        capture(exe,copy,3200)
        pulse=load(copy,'PGenerator.Output')[:,2]
        native=load(copy,'NIaF.LTZone.OutputPotential')[:,2]
        level=load(copy,'NIaF.LTZone.Output')[:,2]
        ref=load(copy,'IaF.Output')[:,2:]
        values=np.column_stack([pulse,native,level,ref])
        if i==0:initial=values
        else:assert np.array_equal(initial,values)
        edges=np.flatnonzero(np.diff(pulse,prepend=0)>.5)
        triggers=np.flatnonzero(np.diff(level,prepend=0)>.5)
        assert len(edges)==len(triggers)==2 and np.all(triggers-edges+1==21)
        grid=np.loadtxt(out/'Sampling/Grid-midpoint-8000.csv.gz',delimiter=',',skiprows=1)
        ix=edges[0]
        np.testing.assert_allclose(values[ix:ix+800],grid[grid[:,1]>1.e-8,:][:800,2:8],atol=1.e-8,rtol=0)
        print(edges,triggers,ref[ref[:,1]>0],max(native[ix+39:ix+800]))
    table(prefix+'Save','cycle app_sha256 model_sha256 parameters_sha256',records)
    for k in ('scheme1','watch','description'):
        shutil.copyfile(d/(k+'.png'),out/'Sampling'/(k+'.png'))

if __name__=='__main__':test(Path(sys.argv[1]).resolve())
