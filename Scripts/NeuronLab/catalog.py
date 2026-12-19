"""Build the offline catalogue. The application does not need these Python modules."""
from worker import *
import struct,zlib
from lxml import etree as xml
from content import lessons, enrich

def store(name,meta,arrays):
    # Same row layout as the worker, compressed in Qt's qCompress format.
    raw=np.column_stack(list(arrays.values())).astype('<f8').tobytes()
    meta.update(columns=list(arrays),rows=len(next(iter(arrays.values()))))
    f=lab/'References'/name
    f.parent.mkdir(parents=True,exist_ok=True)
    f.with_suffix('.dat').write_bytes(struct.pack('>I',len(raw))+zlib.compress(raw,9))
    f.with_suffix('.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8')
def companions(name):
    # Retain variable-step times and raw event levels.
    sources={
        'Fig5':('001-A-0',{'IaF.Output[0]':'b00529p001','CSNM.Output[0]':'b00009p002'}),
        'N02Tree':('009-A-0',{'Spaced.Output[0]':'b00002p003'}),
        'N02Six':('012-A-0',{'SixA.Signal':'b00009p001','SixB.Signal':'b00010p001'}),
        'N02Long':('012-A-0',{'LongA.Signal':'b00001p001','LongB.Signal':'b00002p001'})}
    for line in csvrows(audit/'Results/N05-Saved/Comparison.csv'):
        if line['left']=='MATLAB':
            sources[line['project']]=(line['series'],{'Motor.Signal':'b00004p001','Renshaw.Signal':'b00002p001'})
    if name not in sources:return {}
    series,mapping=sources[name]
    folder=audit/'MATLAB/Direct'
    ports={r['key']:r for r in csvrows(folder/'Ports'/series[:3]/'ports.csv')}
    data={};props={}
    for col,key in mapping.items():
        path=folder/'Signals'/series/(key+'.csv.gz')
        x=np.loadtxt(path,delimiter=',')
        assert x.shape[1]==2 and np.all(np.diff(x[:,0])>0)
        if not data:
            data['t0']=np.r_[x[0,0],x[:-1,0]]
            data['t1']=x[:,0]
        np.testing.assert_array_equal(x[:,0],data['t1'])
        data[col]=x[:,1]
        props[col]=dict(ports[key],sha=hashlib.sha256(path.read_bytes()).hexdigest())
    # hz is only used for playback speed. Recorded times are authoritative.
    store(name+'-sim',dict(kind='Simulink · '+series,hz=(len(x)-1)/x[-1,0],irregular=True,ports=props,version=1),data)
    return dict(series=series,ports=props)
def make(base):
    records=[]
    for ini in files():
        folder=ini.parent
        name=folder.name
        rel=folder.relative_to(samples).as_posix()
        readme=(folder/'README.md').read_text(encoding='utf-8-sig')
        models=next(f for f in folder.glob('*.xml') if f.name.lower().startswith('model'))
        tree=xml.fromstring(models.read_bytes(),xml.XMLParser(encoding='windows-1251'))
        classes={e.tag:e.get('Class') for e in tree[0].find('Components')}
        hz=frequency(ini)
        rec=clocks.get(rel)
        duration=float(rec['duration_s']) if rec else .2
        ids=[t['id'] for t in lessons() if name in t['models']]
        record=dict(name=name,path=rel+'/'+ini.name,title=readme.splitlines()[0].lstrip('# '),topics=ids,
                    classes=classes,hz=hz,seconds=duration,source=hashlib.sha256(models.read_bytes()).hexdigest(),
                    kind='archive' if rec else 'current',group=1 if rel.startswith('CableModel/') else 7)
        meta=dict(hz=hz,version=1,components=classes,kind=record['kind'])
        if rec:
            ref=audit/'Reference-Neuron/Signals'/(name+'.npz')
            assert hashlib.sha256(ref.read_bytes()).hexdigest()==rec['npz_sha256']
            meta['sha']=rec['npz_sha256']
            with np.load(ref) as f:
                t=f['tick_clock'][:,1]
                cols={'t0':t,'t1':t+float(rec['clock_step_us'])*1e-6}
                for key in f.files:
                    if key=='tick_clock':continue
                    y=f[key].reshape(len(t),-1)
                    for i in range(y.shape[1]):cols[key+(f'[{i}]' if y.shape[1]>1 else '')]=y[:,i]
                store(name,meta,cols)
            record.update(fixed=int(rec['fixed_ticks']),ticks=len(t))
        elif (base/rel/'0/trace.json').exists():
            location=base/rel/'0'
            for fix in sys.argv[2:]:
                alt=Path(fix)/rel/'0'
                if (alt/'trace.json').exists():location=alt
            source=json.loads((location/'trace.json').read_bytes())
            cols=source['columns']
            data=np.fromfile(location/'trace.bin','<f8').reshape(-1,len(cols))
            meta.update(build=source['build'],components=source['components'])
            store(name,meta,dict(zip(cols,data.T)))
        record['companion']=companions(name)
        record['pairs']=[r for r in csvrows(audit/'Verified-Map.csv') if r['project']==rel]
        record['paper']=[r for r in csvrows(audit/'Results/Paper-Check.csv') if r['group']==name and int(r['Hz'])==hz]
        record['reconstruction']=name.startswith('NM-PN-') or name in ('CableModelTest','CableNeuronMulti_Lengths','CableNeuronParametersTest')
        header=json.loads((lab/'References'/(name+'.json')).read_bytes())
        raw=zlib.decompress((lab/'References'/(name+'.dat')).read_bytes()[4:])
        obs=np.frombuffer(raw,'<f8').reshape(-1,len(header['columns']))
        record['columns']=header['columns'][2:]
        record['interval']=[0,float(obs[-1,1])]
        record['ticks']=len(obs)
        record['criterion']='exact-float64-same-build'
        record['control_sha256']=hashlib.sha256(raw).hexdigest()
        record['settings']={e.tag:{v.tag:v.text for v in e.findall('Parameters/*') if v.tag in ('Ns','Nd','Nsyn','Delay','PulseLength','Frequency','Mode','ModelVariant','Amplitude','IntegrationMethod','Substeps')} for e in tree[0].find('Components')}
        records.append(record)
    assert len(records)==68 and len(list(lessons()))==18
    (lab/'catalog.json').write_text(json.dumps(dict(**enrich(records),papers=csvrows(audit/"Publications/Publications.csv")),indent=2,ensure_ascii=False),encoding='utf8')
    shutil.copyfile(audit/'Results/Stationary.csv',lab/'Stationary.csv')
if __name__=='__main__':make(Path(sys.argv[1]))
