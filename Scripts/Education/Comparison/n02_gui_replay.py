"""Replay each of three Qt saves against the untouched sample's reference traces."""
from n02_rate_saved import instrument,freq,capture,exe,np,read,table,root,Path,sys,json,shutil
from check_descriptions import verify
import hashlib

def signature(folder):
    m=read(folder/'Model_00.xml').find('Model')
    edges=sorted((e.find('Item').text,e.find('Item').get('Name'),v.text,v.get('Name'))
                 for e in m.find('Links') for v in e.findall('Connector'))
    nodes=sorted((n.getroottree().getpath(n),n.get('Class')) for n in m.iter() if n.get('Class'))
    coords=sorted((n.getroottree().getpath(n),tuple(map(float,n.text.split()))) for n in m.iter('Coord'))
    curves=[v.text for v in read(folder/'Interface.xml').iter('SerieName')]
    assert len(curves)==5 and edges and nodes and coords
    return edges,nodes,coords,curves

base=Path(sys.argv[1]).resolve()
template=base/'template'
batch=next(b for b in json.loads(freq.description.read_text())['batches'] if b['group']=='FF20')
freq.prepare(template,batch,8000)
rows=[]
folder='Results/N02-frequency/'
for project,gui,archive,prefix in [('N02Size',sys.argv[2],'SizeSaved/Signals.npz','saved_'),
                                   ('N02Rate',sys.argv[3],'Saved/N02Rate.npz','')]:
    src=Path('Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison')/project
    original=signature(src)
    with np.load(root/folder/archive) as f:
        baseline={k.removeprefix(prefix):f[k] for k in f if k.startswith(prefix)}
    assert len(baseline)==5
    keys=[key.rsplit('.',1) for key in baseline]
    clocks=None
    sha=hashlib.sha256((src/'README.md').read_bytes().replace(b'\r\n',b'\n')).hexdigest()
    for cycle in range(4):
        source=Path(gui)/str(cycle)/project if cycle else src
        if cycle: assert verify(src,source)[-1]==sha
        for label,a,b in zip(['links','classes','coordinates','plots'],original,signature(source)):
            assert a==b,(project,cycle,label,a[:1],b[:1])
        d=base/project/str(cycle)
        d.mkdir(parents=True)
        for name in ['Model_00.xml','Parameters_00.xml','Interface.xml','README.md','project.ini']:
            shutil.copyfile(source/name,d/name)
        instrument(d,template,keys)
        raw=capture(exe,d,len(baseline['PGenerator.Output']),in_memory=True)
        if cycle==0: clocks=raw['clock'].copy()
        assert np.array_equal(raw['clock'],clocks),(project,cycle,'clock')
        clock_hash=hashlib.sha256(clocks.tobytes()).hexdigest()
        for k,x in baseline.items():
            v=raw[k][:,0]
            assert np.array_equal(v,x),(project,cycle,k)
            rows.append([project,cycle,len(original[0]),len(original[1]),sha,k,len(v),
                         hashlib.sha256(v.tobytes()).hexdigest(),clock_hash])
        print(project,cycle,flush=True)
table(folder+'GUI-Replay','project cycle links nodes description_sha256 signal samples numeric_sha256 clock_sha256',rows)
