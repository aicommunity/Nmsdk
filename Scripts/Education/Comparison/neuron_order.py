"""Compare Build, Copy and the impulse response of an explicit and an automatic graph."""
from campaign import assemble,exe,table,root,sys,save,read,np,Path,xml,setp,hashlib,os,csv
from history import git,lab
from buffered import capture
import gzip

versions={'Base':'0d5f11094','Keep':'5423fc3207','Index':'a81073c4af','Start':'92e54cbb47','Final':'work/nm-education'}
def methods():
    # Keep class layouts, wiring, physical equations and diagnostics constant.
    store=lab/'Nmsdk-PulseLib.git'
    template=git('Libraries/Nmsdk-PulseLib','show','92e54cbb47:Core/NPulseNeuron.cpp')
    key='void NPulseNeuron::UpdateComputationOrder(void)'
    def body(source,k):
        start=source.index(k)
        return source[start:source.index('\n}',start)+2]
    for name,rev in versions.items():
        if name=='Final':continue
        dst=Path('.lab/neuronOrder')/name
        dst.mkdir(exist_ok=False,parents=True)
        old=template if name=='Start' else git(store,'show',rev+':Core/NPulseNeuron.cpp')
        method=body(old,key)
        if name=='Index':
            common=git(store,'show',rev+':Core/NPulseNeuronCommon.cpp')
            refresh=body(common,'void NPulseNeuronCommon::RefreshMembraneIndex(void)')
            # The historical helper lives on the base class. Bind its original
            # body locally to avoid any change to the ABI of the other variants.
            method=method.replace('{\n','{\n auto RefreshMembraneIndex=[this]()'+refresh[refresh.index('{'):]+';\n',1)
        (dst/'NPulseNeuron.cpp').write_bytes(template.replace(body(template,key),method).encode('utf-8'))

if __name__=='__main__' and sys.argv[1]=='prepare':methods()

cases=['Auto','Permuted','Explicit','Deferred','ZoneFirst']
def prepare(d,hz):
    assemble(d,'Order',hz,[dict(id=x,Ns=2,Nd=3,Nsyn=1,Mode=1,Gain=1) for x in cases],
             detail=True,reference=False)
    for f in ['Model_00.xml','Parameters_00.xml']:
        m=read(d/f)
        links=m.find('Model/Links')
        for case in cases:
            key='N'+case
            obj=m.find('Model/Components/'+key)
            if case not in ('Auto','Permuted'):setp(obj,StructureBuildMode=0)
            parts=obj.find('Components')
            if case in ('Deferred','Permuted'):
                for tag in ('LTZone','Soma2','Soma1'):parts.insert(0,parts.find(tag))
            if case=='ZoneFirst':parts.insert(0,parts.find('LTZone'))
            if links is not None:
                for prop in ['SomaSumPotential','DendriticSumPotential']:
                    row=xml.SubElement(links,'elem',Type='ULink')
                    xml.SubElement(row,'Item',Type='ULinkSide',Name=prop,Index='-1').text=key
                    xml.SubElement(row,'Connector',Type='ULinkSide',Name='InputMatrixData',Index='-1').text='Recorder'
        if links is not None:links.set('Size',str(len(links)))
        save(d/f,m)

def observe(d,count):
    old=os.environ.get('NMSDK_EDUCATION_ORDER')
    os.environ['NMSDK_EDUCATION_ORDER']=str(d/'order.tsv')
    try:return capture(exe,d,count,in_memory=True)
    finally:
        if old is not None:os.environ['NMSDK_EDUCATION_ORDER']=old
        else:os.environ.pop('NMSDK_EDUCATION_ORDER',None)

def run(base,key):
    assert key in versions
    sha=hashlib.sha256(exe.read_bytes()).hexdigest()
    for hz in (2000,4000,8000):
        for trial in (1,2):
            d=base/key/f'{hz}-{trial}'
            if (d/'sha').exists():
                assert (d/'sha').read_text()==sha
                continue
            prepare(d,hz)
            observe(d,hz//5)
            (d/'sha').write_text(sha)
            print(key,hz,trial,flush=True)

def report(base):
    from collections import Counter
    rows=[];tree=[];signals=[];stats=Counter()
    for name in versions:
        for hz in (2000,4000,8000):
            d=base/name/f'{hz}-1'
            other=base/name/f'{hz}-2'
            for file in ('trace.tsv','order.tsv','sha'):
                assert (d/file).read_bytes()==(other/file).read_bytes(),(d,file)
            with (d/'trace.tsv').open() as f:
                names=f.readline().rstrip().split('\t')
                values=np.loadtxt(f,ndmin=2)
            assert values.shape==(hz//5,len(names)) and np.isfinite(values).all()
            sig=dict(zip(names,values.T))
            pulse=sig['PGenerator.Output']
            edge=np.flatnonzero(pulse)[0]
            assert edge==hz//10
            auto=sig['NAuto.LTZone.OutputPotential']
            xml_model=read(d/'Model_00.xml')
            with (d/'order.tsv').open() as f:
                parts={(r['neuron'],r['stage']):r for r in csv.DictReader(f,delimiter='\t')}
            for case in cases:
                key='N'+case
                path='Model/Components/'+key+'/Components'
                initial=' '.join(x.tag for x in xml_model.find(path))
                expected=initial if case!='Permuted' else parts['NAuto','Reset']['children']
                for stage in ('Reset','CopyBuild'):
                    fields=parts[key,stage]
                    actual=fields['children']
                    index=fields['membranes']
                    match=' '.join(x for x in actual.split() if x.startswith(('Soma','Dendrite')))==index
                    tree.append([name,hz,case,stage,initial,expected,actual,index,actual==expected,match])
                    if name=='Final':assert match and actual==expected,tree[-1]
                y=sig[key+'.LTZone.OutputPotential']
                total=sig[key+'.SomaSumPotential']
                channels=sum(sig[f'{key}.Soma{i}.{sign}Channel.Output'] for i in [1,2] for sign in ('Exc','Inh'))/2
                err=np.max(abs(total-channels))
                lag=np.argmax(y[edge:])-np.argmax(auto[edge:])
                delta=np.max(abs(y-auto))
                rows.append([name,hz,case,edge,lag,delta,err,hashlib.sha256(y.astype('<f8').tobytes()).hexdigest(),
                             (d/'sha').read_text()])
                for j in range(len(y)):
                    signals.append([name,hz,case,j,pulse[j],channels[j],total[j],y[j]])
                if name=='Final':
                    assert err<1.e-14,(name,hz,case,err)
                    if case in ('Auto','Permuted','Explicit'):assert delta<1.e-14,(hz,case,delta)
                stats[name,'order']+=int(tree[-2][-2])
                stats[name,'index']+=int(tree[-2][-1] and tree[-1][-1])
                stats[name,'sum']+=int(err<1.e-14)
    out='Results/Order/'
    table(out+'Topology','version Hz case stage XML expected actual membrane_index order_correct index_correct',tree)
    table(out+'Comparison','version Hz case input_tick peak_lag_ticks max_diff_from_auto_au max_soma_sum_error_au signal_sha256 console_sha256',rows)
    with (root/(out+'Signals.csv.gz')).open('wb') as f:
        with gzip.GzipFile(fileobj=f,mode='wb',mtime=0) as z:
            z.write(b'version,Hz,case,tick,input,channels_mean_au,soma_output_au,zone_input_au\n')
            for line in signals:z.write((','.join(map(str,line))+'\n').encode())
    print(stats)

if __name__=='__main__' and sys.argv[1]!='prepare':
    folder=Path(sys.argv[1]).resolve()
    if sys.argv[2]=='report':report(folder)
    else:run(folder,sys.argv[2])
