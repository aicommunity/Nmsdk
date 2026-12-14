"""Replay all 29 saved samples against the pre-wiring trace digests."""
from n02_rate_saved import instrument,freq,capture,exe,np,read,save,table,root,Path,sys,json,shutil
from check_descriptions import samples,verify
import csv,hashlib
from collections import defaultdict

def digest(data):return hashlib.sha256(data).hexdigest()

def prepare(d,template,keys):
    for name in ('Model_00.xml','Parameters_00.xml'):
        tree=read(d/name)
        nodes=tree.find('Model/Components')
        old=nodes.find('Recorder')
        if old is None:continue
        nodes.remove(old)
        if name.startswith('Model'):
            links=tree.find('Model/Links')
            for row in list(links):
                for connector in row.findall('Connector'):
                    if connector.text=='Recorder':row.remove(connector)
                if len(row)==1:links.remove(row)
        save(d/name,tree)
    instrument(d,template,keys)

def main():
    base=Path(sys.argv[1]).resolve()
    base.mkdir()
    template=base/'template'
    batch=next(b for b in json.loads(freq.description.read_text())['batches'] if b['group']=='FF20')
    freq.prepare(template,batch,8000)
    binary=digest(exe.read_bytes())
    projects=defaultdict(list)
    for file in ('GUI-Replay/Comparison','N02-frequency/GUI-Replay','Article-GUI-Replay'):
        with (root/'Results'/(file+'.csv')).open(encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                projects[r['project'],int(r['cycle'])].append(r)
    assert len(projects)==116
    rows=[]
    controls=[]
    midpoint={}
    # Reuse only independently verified, unchanged rows of the first pass.
    cached={}
    if '--reuse-legacy' in sys.argv:
        with (root/'Results/Wiring-Legacy.csv').open(encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                cached[r['project'],int(r['cycle']),r['key']]=r
    for (name,cycle),items in sorted(projects.items()):
        article='cell' in items[0]
        src=samples/('Article2022' if article else 'ModelComparison')/name
        source=src
        if cycle:
            source,=[Path(q)/str(cycle)/name for q in (sys.argv[2:3] if name=="IaFMidpoint" else sys.argv[3:]) if (Path(q)/str(cycle)/name).is_dir()]
            verify(src,source)
        d=base/name/str(cycle)
        d.mkdir(parents=True)
        files=['Model_00.xml','Parameters_00.xml','Interface.xml','README.md','project.ini']
        for f in files:shutil.copyfile(source/f,d/f)
        signature=digest(b''.join(bytes.fromhex(digest((d/f).read_bytes())) for f in files))
        if cached and name!='IaFMidpoint':
            for r in items:
                k=r.get('signal') or r['cell']+'.Output'
                prev=cached[name,cycle,k]
                prior=r.get('sha256') or r['numeric_sha256']
                assert prev['prior_sha256']==prev['current_sha256']==prior
                assert prev['source_sha256']==signature and prev['console_sha256']==binary
                rows.append([name,cycle,k,prev['samples'],prev['values'],prior,prior,True,signature,binary,prior,True])
            continue
        if not article:prepare(d,template,[r['signal'].rsplit('.',1) for r in items])
        count=int(items[0].get('steps') or items[0]['samples'])
        data=capture(exe,d,count,in_memory=True)
        if name=='IaFMidpoint':
            assert np.array_equal(np.flatnonzero(data['NIaF.LTZone.Output']),[820,2420])
            if cycle==0:
                np.savez_compressed(root/'Results/Wiring-IaFMidpoint.npz',**data)
            off=base/'disabled'/str(cycle)
            off.mkdir(parents=True)
            for f in files:shutil.copyfile(d/f,off/f)
            for f in files[:2]:
                tree=read(off/f)
                key='Model/Components/NIaF/Components/Soma1/Components/ExcChannel/Parameters/UseMidpointCurrent'
                assert tree.findtext(key)=='1'
                tree.find(key).text='0'
                save(off/f,tree)
            delayed=capture(exe,off,count,in_memory=True)
            assert np.array_equal(np.flatnonzero(delayed['NIaF.LTZone.Output']),[821,2421])
            for r in items:
                k=r['signal']
                assert digest(delayed[k].tobytes())==r['sha256']
                controls.append([cycle,k,r['sha256'],digest(delayed[k].tobytes()),digest(data[k].tobytes()),
                                 np.count_nonzero(data[k]!=delayed[k]),np.max(abs(data[k]-delayed[k]))])
                if not cycle:midpoint[k]=digest(data[k].tobytes())
        for r in items:
            key=r.get('signal') or r['cell']+'.Output'
            x=data[key]
            if article:x=np.column_stack([data['PGenerator.Output'][:,0],x])
            if 'clock_sha256' in r:
                assert digest(data['clock'].tobytes())==r['clock_sha256']
                x=x[:,0]
            actual=digest(x.tobytes())
            prior=r.get('sha256') or r['numeric_sha256']
            reference=midpoint[key] if name=='IaFMidpoint' else prior
            rows.append([name,cycle,key,count,x.size,prior,actual,prior==actual,signature,binary,reference,reference==actual])
        print(name,cycle,sum(not r[-1] for r in rows),flush=True)
    table('Results/Wiring-Control','cycle signal old_sha256 disabled_sha256 enabled_sha256 differing max_delta',controls)
    table('Results/Wiring-Replay','project cycle key samples values prior_sha256 current_sha256 matches_archive source_sha256 console_sha256 reference_sha256 matches_reference',rows)
    assert all(r[-1] for r in rows) and len(controls)==24 and sum(not r[7] for r in rows)==8

if __name__=='__main__':main()
