"""Verify the rate and the actual spikes of NPulseSimpleLTZone at its limit."""
from registry_lifecycle import make,observe,exe,table,root,sys,Path,hashlib,read
from buffered import capture
from native import setp
from midpoint import store_pair
from lxml import etree as xml
import numpy as np
from copy import deepcopy

cases=[(0,100),(50,100),(100,100),(150,100),(200,100),(200,50),(100,0),(100.0005,100)]
target='Parameters/Elements/Limit'

def setup(d):
    sources=[]
    for key in ['NPulseRestSource','NPSimpleLTZone']:
        p=d/key
        make(p)
        observe(p,key,NMSDK_EDUCATION_EXPORT=str(p/'factory.xml'))
        obj=read(p/'factory.xml')[0]
        obj.remove(obj.find('Links'))
        sources.append(obj)
    make(d/'project')
    tree=read(d/'project'/'Model_00.xml')
    comp=tree.find('Model/Components')
    rec=comp.find('Recorder')
    comp.clear()
    links=tree.find('Model/Links')
    links.clear()
    links.set('Type','ULinksList')
    def link(src,name,dst,port):
        edge=xml.SubElement(links,'elem',Type='ULink')
        xml.SubElement(edge,'Item',Type='ULinkSide',Name=name,Index='-1').text=src
        xml.SubElement(edge,'Connector',Type='ULinkSide',Name=port,Index='-1').text=dst
        return edge
    for i,(signal,limit) in enumerate(cases):
        src,zone=deepcopy(sources)
        src.tag=f'Source{i}'
        zone.tag=f'Zone{i}'
        setp(src,Amplitude=signal)
        setp(zone,MaxFrequency=limit)
        comp.extend([src,zone])
        edge=link(src.tag,'Output',zone.tag,'Inputs')
        xml.SubElement(edge,'Connector',Type='ULinkSide',Name='InputMatrixData',Index='-1').text='Recorder'
        for port in ['Output','OutputFrequency']:link(zone.tag,port,'Recorder','InputMatrixData')
    comp.append(rec)
    comp.set('Size',str(len(comp)))
    links.set('Size',str(len(links)))
    store_pair(tree,d/'project')

def run(d,version):
    assert version in ('before','fixed')
    target_dir=root/target
    target_dir.mkdir(exist_ok=True,parents=True)
    records=[]
    for trial in [1,2]:
        path=d/str(trial)
        setup(path)
        a=capture(exe,path/'project',2000,in_memory=True)
        if trial==1:
            first=a
            np.savez_compressed(target_dir/(version+'.npz'),**a)
        else:
            assert first.keys()==a.keys()
            for key,signal in a.items():assert np.array_equal(signal,first[key])
        for i,(signal,limit) in enumerate(cases):
            level=a[f'Zone{i}.Output'][:,0]
            freq=a[f'Zone{i}.OutputFrequency'][:,0]
            assert np.all(a[f'Source{i}.Output']==signal)
            hits=np.flatnonzero(np.diff(level,prepend=0)>0)
            expected=min(signal,limit)
            assert np.all(freq==(expected if version=='fixed' else signal))
            if version=='fixed' or signal<=limit:
                assert len(hits)==expected
                if expected:assert np.all(np.diff(hits)==2000/expected)
            records.append([trial,i,signal,limit,freq[0],len(hits),hashlib.sha256(level.tobytes()).hexdigest(),
                            hashlib.sha256(exe.read_bytes()).hexdigest()])
    table(target+'/'+version,'trial case input limit_Hz reported_Hz pulses level_sha256 console_sha256',records)

def verify():
    target_dir=root/target
    records=[]
    with np.load(target_dir/'before.npz') as old,np.load(target_dir/'fixed.npz') as new:
        for i,(signal,limit) in enumerate(cases):
            field=f'Zone{i}.Output'
            hits=lambda x:np.flatnonzero(np.diff(x[field][:,0],prepend=0)>0)
            assert np.array_equal(old[f'Source{i}.Output'],new[f'Source{i}.Output'])
            same=np.array_equal(old[field],new[field])
            assert same==(signal<=limit)
            assert len(hits(new))==min(signal,limit)
            records.append([i,signal,limit,len(hits(old)),len(hits(new)),same])
    table(target+'/Comparison','case input limit_Hz before_events fixed_events equal_levels',records)

if __name__=='__main__':
    if len(sys.argv)==3:run(Path(sys.argv[1]).resolve(),sys.argv[2])
    else:verify()
