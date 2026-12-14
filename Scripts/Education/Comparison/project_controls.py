"""C0 and C1 single-factor controls, each on the same recorded pulse as the C4 pair."""
from copy import deepcopy
from campaign import assemble, execute, load, read, save, table, root, spec, setp, xml, Path, np, hashlib, json, sys
from native import samples

plan=json.loads((root/'Experiments/ProjectControls.json').read_text())
batch=next(b for b in json.loads(spec.read_text())['batches'] if b['group']=='Fig5')
dest='Results/ProjectControls/'
def profiles(f):
    return ['C0','C1']+(['Single'] if f['active']>1 else [])+f['factors']+['C4']


def prepare(d,f,hz):
    case=next(x for x in batch['cases'] if x['id']==f['target'])
    assemble(d,'ProjectControls',hz,[case],'C4',bio2=f['name']=='Bio2')
    uid=f['cell']
    for file in ('Model_00.xml','Parameters_00.xml'):
        original=read(samples/f['project']/file)
        path=d/file
        doc=read(path)
        comp=doc.find('Model/Components')
        def clone(source):
            return deepcopy(source.find('Model/Components/'+uid))
        for pos,mode in enumerate(profiles(f)[:-1]):
            cell=clone(original)
            if mode=='C0':
                cell=deepcopy(comp.find('N'+case['id']))
                for params in cell.iter('Parameters'):
                    for field in list(params):
                        if field.tag!='Coord':params.remove(field)
            cell.tag=mode
            setp(cell,Coord=f'18 {14+9*pos} 1')
            soma=cell.find('Components/Soma1/Components')
            syn=soma.find('ExcSynapse1')
            if mode=='Level':setp(syn,UsePulseSignal=False)
            if mode=='Resistance':setp(syn,Resistance=2e7/case['Gain'])
            if mode=='Capacity' and f['name']=='IaF':setp(soma.find('ExcChannel'),Cm=250e-12)
            if mode=='Threshold':setp(cell.find('Components/LTZone'),Threshold=-.055)
            if f['name']!='IaF':
                for channel in ['ExcChannel','InhChannel']:
                    if mode=='Capacity':setp(soma.find(channel),Capacity=1e-9)
                    if mode=='Feedback':setp(soma.find(channel),FBResistance=1e7)
            comp.insert(len(comp)-1,cell)
        comp.set('Size',str(len(comp)))
        if file=='Model_00.xml':
            links=doc.find('Model/Links')
            pulse=next(e for e in links if e.findtext('Item')=='PGenerator')
            for mode in profiles(f)[:-1]:
                source=links if mode=='C0' else original.find('Model/Links')
                tag='N'+case['id'] if mode=='C0' else uid
                driven=0
                for e in list(source):
                    src=e.findtext('Item')
                    targets=[x for x in e.findall('Connector') if x.text.startswith(tag+'.')]
                    if not targets:continue
                    if src=='PGenerator':
                        edge=pulse
                    else:
                        assert src.startswith(tag+'.'),src
                        edge=xml.SubElement(links,'elem',Type='ULink')
                        edge.append(deepcopy(e.find('Item')))
                        edge.find('Item').text=mode+src[len(tag):]
                    for node in targets:
                        if src=='PGenerator':
                            if mode!='C1' and node.text!=tag+'.Soma1.ExcSynapse1':continue
                            driven+=1
                        link=deepcopy(node)
                        link.text=mode+node.text[len(tag):]
                        edge.append(link)
                assert driven==(f['active'] if mode=='C1' else 1)
                for port in ['OutputPotential','Output']:
                    edge=xml.SubElement(links,'elem',Type='ULink')
                    xml.SubElement(edge,'Item',Type='ULinkSide',Name=port,Index='-1').text=mode+'.LTZone'
                    xml.SubElement(edge,'Connector',Type='ULinkSide',Name='InputMatrixData',Index='-1').text='Recorder'
            links.set('Size',str(len(links)))
        save(path,doc)


def run(exe,base):
    for f in plan['families']:
        for hz in plan['frequency_hz']:
            for trial in range(1,plan['repeat']+1):
                d=base/f['name']/str(hz)/str(trial)
                if (d/'verified').exists():
                    assert (d/'verified').read_text()==hashlib.sha256(exe.read_bytes()).hexdigest()
                    continue
                prepare(d,f,hz)
                execute(exe,d,['-s','-t',str(plan['duration_s']),'-S','-x'],d/'run.log')
                for m in profiles(f):
                    k='N'+f['target'] if m=='C4' else m
                    x=load(d,k+'.LTZone.OutputPotential')
                    assert len(x)==round(hz*plan['duration_s']) and np.isfinite(x).all()
                (d/'verified').write_text(hashlib.sha256(exe.read_bytes()).hexdigest())
                print(f['name'],hz,trial,flush=True)

def flatten(cell):
    values={}
    def visit(node,prefix):
        values[prefix+'Class']=node.get('Class')
        for field in node.find('Parameters'):
            if field.tag!='Coord':
                values[prefix+field.tag]=field.text or ''
        for child in node.findall('Components/*'):
            visit(child,prefix+child.tag+'.')
    visit(cell,'')
    return values


def links(n,uid):
 def remap(text):
  return 'cell'+text[len(uid):] if text.startswith(uid+'.') else text
 return sorted((remap(edge.findtext('Item')),edge.find('Item').get('Name'),remap(x.text),x.get('Name')) for edge in n.find('Model/Links') for x in edge.findall('Connector') if x.text.startswith(uid+'.'))

def validate_source(f,doc,configs):
    def canonical(x):
        try:return float(x.replace(',','.'))
        except ValueError:return x.strip()
    for name in ('Model_00.xml','Parameters_00.xml'):
        source=read(samples/f['project']/name)
        prev=flatten(source.find('Model/Components/'+f['cell']))
        current=configs['C1']
        for field,v in prev.items():
            assert canonical(current[field])==canonical(v),(f['project'],field)
        assert all(field.endswith('.UseClippedInhibition') and current[field]=='0'
                   for field in current.keys()-prev.keys()-{'Driven'})
        if name=='Model_00.xml':
            original=links(source,f['cell'])
            assert original==links(doc,'C1')
            reduced=[e for e in original if e[0]!='PGenerator' or e[2]=='cell.Soma1.ExcSynapse1']
            for control in f['factors']+(['Single'] if f['active']>1 else []):
                assert reduced==links(doc,control)


def collect(d,f,hz):
    doc=read(d/'Model_00.xml')
    comp=doc.find('Model/Components')
    params=read(d/'Parameters_00.xml').find('Model/Components')
    pulse=load(d,'PGenerator.Output')
    assert len(pulse)==round(plan['duration_s']*hz)
    assert np.array_equal(pulse[:,0],np.arange(len(pulse)))
    stim=plan['stimulus']
    expected=np.zeros(len(pulse))
    for start in np.arange(stim['delay_s'],plan['duration_s'],1/stim['frequency_hz']):
        i=round(start*hz)
        expected[i:i+round(stim['width_s']*hz)]=stim['amplitude']
    assert np.array_equal(pulse[:,2],expected)
    target=f['target']
    def fetch(name):
        x=load(d,name)
        assert np.array_equal(x[:,:2],pulse[:,:2]) and np.isfinite(x).all()
        return x[:,2:]
    ref=fetch(target+'.Output')
    data={'pulse':pulse,'reference':ref}
    configs={}
    for m in profiles(f):
        k='N'+target if m=='C4' else m
        data[m]=np.column_stack([fetch(k+'.LTZone.OutputPotential'),fetch(k+'.LTZone.Output')])
        assert data[m].shape==(len(pulse),2)
        conf=flatten(comp.find(k))
        assert conf==flatten(params.find(k)),(f['name'],m)
        conf['Driven']=str(sum(c.text.startswith(k+'.') for e in doc.find('Model/Links')
                               if e.findtext('Item')=='PGenerator' for c in e.findall('Connector')))
        assert int(conf['Driven'])==(f['active'] if m=='C1' else 1)
        configs[m]=conf
    validate_source(f,doc,configs)
    archived=np.loadtxt(root/'Results/Traces'/f'Fig5-{target}-{hz}.csv.gz',delimiter=',',skiprows=1)
    assert np.array_equal(archived[:,2],pulse[:,2]) and np.array_equal(archived[:,5:],ref)
    if f['name']!='Bio2':
        assert np.array_equal(archived[:,3:5],data['C4'])
    return data,configs


def report(base):
    records=[];settings=[];controls=[];repeats=[]
    out=root/dest
    out.mkdir(exist_ok=True,parents=True)
    for f in plan['families']:
        family=f['name']
        fixed=None
        for hz in plan['frequency_hz']:
            path=base/family/str(hz)
            data,configs=collect(path/'1',f,hz)
            other,second=collect(path/'2',f,hz)
            assert configs==second
            binary,={(path/str(j)/'verified').read_text() for j in (1,2)}
            for key,x in data.items():
                assert x.tobytes()==other[key].tobytes()
                repeats.append([family,hz,key,len(x),x.shape[1],hashlib.sha256(x.tobytes()).hexdigest(),binary])
            if fixed is None:
                fixed=configs
                for m,conf in configs.items():
                    src='Single' if 'Single' in configs and m in f['factors'] else 'C1'
                    changed={key for key in conf.keys()|configs[src].keys() if conf.get(key)!=configs[src].get(key)}
                    if m in f['factors'] or m=='Single':
                        factor={'Single':'Driven','Level':'UsePulseSignal','Resistance':'Resistance',
                                'Feedback':'FBResistance','Capacity':'Cm' if family=='IaF' else 'Capacity',
                                'Threshold':'Threshold'}[m]
                        assert {k.split('.')[-1] for k in changed}=={factor},(family,m,changed)
                    for key in sorted(conf):
                        settings.append([family,m,key,conf[key],src,int(key in changed)])
            assert configs==fixed,(family,hz)
            np.savez_compressed(out/f'{family}-{hz}.npz',**data)
            pulse=data['pulse']
            edge=np.flatnonzero(pulse[:,2])[0]
            t=(np.arange(len(pulse))-edge+1)*1000/hz
            peak=(t>=5)&(t<=100)
            after=t>0
            ref=data['reference']
            times=t[ref[:,1]>0]-1000/hz+ref[ref[:,1]>0,2]*1000
            times=times[times>=0]
            for m,values in configs.items():
                v,level=data[m].T
                high=level>0
                events=t[high & ~np.r_[False,high[:-1]]]
                fired=events[events>0]
                delta=v[after]-ref[after,0]
                records.append([family,hz,m,values['Driven'],v[edge-1],v[peak].max(),t[peak][v[peak].argmax()],
                                sum(events<=0),len(fired),fired[0] if fired.size else None,len(times),times[0] if times.size else None,
                                ref[peak,0].max(),abs(v[peak].max()-ref[peak,0].max()),abs(delta).max(),np.sqrt(np.mean(delta**2))])
                if m in f['factors'] or m=='Single':
                    parent='Single' if 'Single' in configs and m!='Single' else 'C1'
                    dv=v-data[parent][:,0]
                    diff=np.flatnonzero((dv!=0)|(level!=data[parent][:,1]))
                    controls.append([family,hz,parent,m,t[diff[0]] if diff.size else None,
                                     abs(dv[after]).max(),v[peak].max()-data[parent][peak,0].max(),
                                     np.count_nonzero(level!=data[parent][:,1])])
    for hz in plan['frequency_hz']:
        with np.load(out/f'Bio-{hz}.npz') as a, np.load(out/f'Bio2-{hz}.npz') as b:
            assert np.array_equal(a['C4'],b['C4'])
    table(dest+'Measurements' ,'family Hz profile driven initial_au peak_au peak_ms prestimulus count first_ms ref_count ref_first_ms ref_peak_au peak_error_au max_error_au rms_error_au',records)
    table(dest+'Parameters','family profile path value compared_to changed',settings)
    table(dest+'Factors','family Hz parent change first_difference_ms max_shift_au peak_shift_au unequal_level_samples',controls)
    table(dest+'Repeat','family Hz signal rows columns both_sha256 console_sha256',repeats)


if __name__=='__main__':
    base=Path(sys.argv[2]).resolve()
    run(Path(sys.argv[1]).resolve(strict=True),base)
    report(base)
