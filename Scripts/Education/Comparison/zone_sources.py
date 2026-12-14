"""Use isolated copies of both XML layers for all archived simple LT zones."""
from zone_limit import *
from native import save
import subprocess

def collect():
    names=subprocess.check_output(['git','-C','Bin','grep','-lz','NPSimpleLTZone','--','*Model_00.xml'])
    for name in sorted(names.decode().strip(chr(0)).split(chr(0))):
        path=Path('Bin')/name
        model=read(path)
        params=read(path.with_name('Parameters_00.xml'))
        for zone in model.findall('.//*[@Class="NPSimpleLTZone"]'):
            key=model.getroottree().getelementpath(zone)
            other=params.find(key)
            assert other.get('Class')==zone.get('Class')
            for n in (zone,other):
                assert n.getparent().getparent().get('Class')=='NSimpleAfferentNeuron'
                assert float(n.findtext('Parameters/MaxFrequency'))==100
                assert not n.findall('Links/*')
            yield name,key,zone,other

def inputs(archived):
    import gzip
    path=root/target/'Inputs.xml.gz'
    if not archived:
        doc=xml.Element('Zones')
        for file,key,model,params in collect():
            node=xml.SubElement(doc,'Zone',file=file,path=key)
            for tag,data in [('Model',model),('Parameters',params)]:
                xml.SubElement(node,tag).append(deepcopy(data))
        path.write_bytes(gzip.compress(xml.tostring(doc,encoding='utf-8'),mtime=0))
    doc=xml.fromstring(gzip.decompress(path.read_bytes()))
    for item in doc:
        yield item.get('file'),item.get('path'),item.find('Model')[0],item.find('Parameters')[0]

def replay(work,label,archived=False):
    records=[]
    sources=list(inputs(archived))
    assert len(sources)==88
    sha=hashlib.sha256(exe.read_bytes()).hexdigest()
    for signal in [50,100,200]:
        d=work/str(signal)
        setup(d)
        folder=d/'project'
        for file,j in [('Model_00.xml',2),('Parameters_00.xml',3)]:
            tree=read(folder/file)
            comp=tree.find('Model/Components')
            src=comp.find('Source0')
            rec=comp.find('Recorder')
            comp.clear()
            comp.append(src)
            setp(src,Amplitude=signal)
            if j==2:
                links=tree.find('Model/Links')
                for edge in list(links)[3:]:links.remove(edge)
                outs=list(links)[1:]
                for edge in outs:links.remove(edge)
                side=links[0].find('Connector')
                links[0].remove(side)
            for i,source in enumerate(sources):
                zone=deepcopy(source[j])
                zone.tag=f'Zone{i}'
                for row in zone.findall('Links'):zone.remove(row)
                comp.append(zone)
                if j==2:
                    pin=deepcopy(side)
                    pin.text=zone.tag
                    links[0].append(pin)
                    for edge in outs:
                        copy=deepcopy(edge)
                        copy.find('Item').text=zone.tag
                        links.append(copy)
            comp.append(rec)
            comp.set('Size',str(len(comp)))
            if j==2:links.set('Size',str(len(links)))
            save(folder/file,tree)
        a=capture(exe,folder,2000,in_memory=True)
        assert np.all(a['Source0.Output']==signal)
        np.savez_compressed(root/target/f'{label}-{signal}.npz',**a)
        expected=min(signal,100) if label=='fixed' else signal
        for i,(name,key,_,params) in enumerate(sources):
            active=int(params.findtext('Parameters/Activity'))
            rate=expected if active else 0
            level=a[f'Zone{i}.Output'][:,0]
            freq=a[f'Zone{i}.OutputFrequency'][:,0]
            events=int(sum(np.diff(level,prepend=0)>0))
            assert np.all(freq==rate) and events==rate,(signal,i,key,events,min(freq),max(freq))
            records.append([name,key,i,active,signal,100,freq[0],events,hashlib.sha256(level.tobytes()).hexdigest(),sha])
        print(label,signal,len(sources),flush=True)
    table(target+'/'+label+'-sources','file component index active input limit_Hz reported_Hz events level_sha256 console_sha256',records)

if __name__=='__main__':replay(Path(sys.argv[1]).resolve(),sys.argv[2],'--archive' in sys.argv[3:])
