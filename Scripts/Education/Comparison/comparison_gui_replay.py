"""Numerically replay the comparison GUI samples other than N02Rate and N02Size."""
from n02_rate_saved import instrument,freq,capture,exe,np,read,save,table,root,Path,sys,json,shutil
from check_descriptions import samples,verify
import hashlib,re

base=Path(sys.argv[1]).resolve()
template=base/'template'
batch=next(b for b in json.loads(freq.description.read_text())['batches'] if b['group']=='FF20')
if not template.exists():freq.prepare(template,batch,8000)
folder='Results/GUI-Replay'
out=root/folder
out.mkdir(parents=True,exist_ok=True)
rows=[]
files=['Model_00.xml','Parameters_00.xml','Interface.xml','README.md','project.ini']
binary=hashlib.sha256(exe.read_bytes()).hexdigest()
for src in sorted((samples/'ModelComparison').iterdir()):
    name=src.name
    if not src.is_dir() or name in ('N02Rate','N02Size'):continue
    gui,=[Path(q) for q in sys.argv[2:] if (Path(q)/'3'/name).is_dir()]
    hz=int(re.search(rb'<GlobalTimeStep>([0-9]+)',(src/'project.ini').read_bytes())[1])
    stop=10 if name=='N03Capacity' else .4 if name in ('IaFComparison','IaFMidpoint','SingleComparison','SlowComparison') else 1
    count=round(hz*stop)
    for cycle in range(4):
        source=gui/str(cycle)/name if cycle else src
        if cycle: verify(src,source)
        keys=[]
        for node in read(source/'Interface.xml').iter('SerieName'):
            assert node.text.endswith('(0, 0)')
            keys.append(tuple(node.text[:-6].split(': ')))
        d=base/name/str(cycle)
        datafile=d/'observed.npz'
        digest=[binary,count]+[hashlib.sha256((source/f).read_bytes()).hexdigest() for f in files]
        marker=d/'done.json'
        if marker.exists():
            assert json.loads(marker.read_text())==digest
        else:
            d.mkdir(parents=True)
            for f in files:shutil.copyfile(source/f,d/f)
            model=read(d/files[0]).find('Model')
            if model.find('Components/Recorder') is not None:
                for f in files[:2]:
                    tree=read(d/f)
                    nodes=tree.find('Model/Components')
                    nodes.remove(nodes.find('Recorder'))
                    if f==files[0]:
                        links=tree.find('Model/Links')
                        for row in list(links):
                            for connector in row.findall('Connector'):
                                if connector.text=='Recorder':row.remove(connector)
                            if len(row)==1:links.remove(row)
                    save(d/f,tree)
            instrument(d,template,keys)
            data=capture(exe,d,count,in_memory=True)
            np.savez_compressed(datafile,**{a+'.'+b:data[a+'.'+b] for a,b in keys})
            marker.write_text(json.dumps(digest))
        with np.load(datafile) as data:
            assert len(data)==len(keys)
            if cycle==0:
                baseline=dict(data)
                shutil.copyfile(datafile,out/(name+'.npz'))
            for k,v in data.items():
                assert v.shape[0]==count and np.isfinite(v).all()
                assert np.array_equal(v,baseline[k]),(name,cycle,k,np.max(abs(v-baseline[k])))
                rows.append([name,cycle,hz,count,k,v.shape[1],v[:,0].min(),v[:,0].max(),hashlib.sha256(v.tobytes()).hexdigest()])
        print(name,cycle,flush=True)
assert len(set(r[0] for r in rows))==18
table(folder+'/Comparison','project cycle Hz steps signal columns min0 max0 sha256',rows)
