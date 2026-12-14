"""Check both signal directions and actual linked state after three save cycles."""
import shutil
from native_edges import (Path,sys,exe,digest,prepare_case,xml,setp,late,capture,execute,read,
    directory,table,np,checksum,json,protocol)
from math import exp,log
from functools import lru_cache

@lru_cache(maxsize=1)
def quadrature():return np.polynomial.legendre.leggauss(12)

def reference(offsets,hz,mean):
    # For this N05 scheme k=2, R=100 Mohm. Integrate conductance on
    # positive pieces by Gaussian quadrature, without using the C++ moments.
    dt=1./hz
    rho=0.;level=0
    x,w=quadrature()
    result=[]
    for on,off in offsets:
        events=sorted((a,b) for a,b in [(on,1),(off,0)] if a>=0)
        start=0.;area=0.;mid=None
        for stop,new in events+[(dt,None)]:
            if stop>start:
                tau=.001 if level else .01
                length=stop-start
                def concentration(t):return level+(rho-level)*np.exp(-t/tau)
                def conductance(q):return np.maximum(8*q*(1-2*q),0.)*1e-8
                if start<=dt/2<=stop:mid=conductance(concentration(dt/2-start))
                if mean:
                    points=[0.,length]
                    if (rho-.5)*(concentration(length)-.5)<0:
                        points.insert(1,tau*log((rho-level)/(.5-level)))
                    for a,b in zip(points,points[1:]):
                        area+=.5*(b-a)*np.dot(w,conductance(concentration((a+b)*.5+(b-a)*.5*x)))
                rho=level+(rho-level)*exp(-length/tau)
            if new is not None:
                assert new==1-level
                level=new
            start=stop
        result.append(area/dt if mean else mid)
    return np.array(result)

def check(base):
    hz=8000
    b,=[r for r in json.loads(protocol.read_text(encoding='utf-8'))['batches']
        if r['hz']==[hz] and r['group']=='Y2021T200K2']
    paths=[('NMotor','NRenshaw.Soma1.ExcSynapse1',0),('NRenshaw','NMotor.Dendrite1_3.InhSynapse1',1)]
    reports=[];cycles=[]
    for profile in ['both','mean']:
        model=base/profile
        prepare_case(model,b,hz,profile)
        tree=read(model/'Model_00.xml')
        links=tree.find('Model/Links')
        dst=paths[0][1]
        q,=[e for e in links if e.find('Item').text==dst and e.find('Item').get('Name')=='Output']
        xml.SubElement(q,'Connector',Type='ULinkSide',Name='InputMatrixData',Index='-1').text='Recorder'
        setp(tree.find('Model/Components/Recorder'),ManualModeEnabled=True,ManualModeSwitch=False)
        late.midpoint.store_pair(tree,model)
        for cycle in range(4):
            if cycle:
                execute(exe,model,['-s','-t','0.01','-S','-x'],model/f'save{cycle}.log')
            d=base/f'{profile}-{cycle}'
            d.mkdir()
            for f in ['project.ini','Interface.xml','Model_00.xml','Parameters_00.xml']:
                shutil.copyfile(model/f,d/f)
            data=capture(exe,d,hz,in_memory=True)
            np.savez_compressed(d/'states.npz',**data)
            # Archive the exact documents before the recorder was set to manual.
            for name in ['Model_00.xml','Parameters_00.xml']:shutil.copyfile(model/name,d/name)
            for src,dst,lag in paths:
                offsets=data[src+'.LTZone.SwitchOffset']
                actual=data[dst+'.Output'][:,0]
                expect=reference(offsets,hz,profile=='mean')
                assert max(actual)>0.
                errors=[max(abs(actual-expect)),max(abs(actual-np.r_[0.,expect[:-1]]))]
                assert errors[lag]<1.e-19 and errors[1-lag]>1.e-12,(profile,cycle,dst,errors)
                reports.append([profile,cycle,src,dst,lag,hz,*errors,max(actual),digest(d/'trace.tsv')])
                for name in ['Model_00.xml','Parameters_00.xml']:
                    tree=read(model/name)
                    node=tree.find('Model/Components/'+dst.replace('.','/Components/'))
                    assert node is not None
                    assert int(node.findtext('Parameters/UseMeanConductance'))==int(profile=='mean')
                    if name.startswith('Model'):
                        assert node.get('Class')=='NPulseSynapseEdges'
                        for field,target in [('SwitchOffset','InputSwitchOffset'),('Output','Input')]:
                            ends=[c for e in tree.findall('Model/Links/elem') if e.find('Item').text==src+'.LTZone'
                                  and e.find('Item').get('Name')==field for c in e.findall('Connector')
                                  if c.text==dst and c.get('Name')==target]
                            assert len(ends)==1
                    cycles.append([profile,cycle,dst,name,digest(model/name),checksum(data)])
            if not cycle:first=checksum(data)
            else:assert first==checksum(data)
            print(profile,cycle,flush=True)
    table(directory+'/Conductance','mode cycle source destination expected_lag samples max_error_same_S max_error_late_S peak_S trace_sha256',reports)
    table(directory+'/SaveCycles','mode cycle destination file xml_sha256 arrays_sha256',cycles)
if __name__=='__main__':check(Path(sys.argv[1]).resolve())
