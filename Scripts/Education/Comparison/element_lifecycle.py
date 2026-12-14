"""Inventory registered PulseLib elements separately from the whole neuron prototypes."""
from registry_lifecycle import *
from registry import capture as listing
import re

target='Parameters/Elements'
def selected(name):
    return (re.fullmatch(r'N\w+',name) and ('Trainer' not in name or name=='NSynapseTrainerStdp') and
            (name in ('NPulseRestSource','NPGenerator','NReceptor') or 'Neuron' in name and 'CGenerator' in name or any(word in name for word in ('Channel','Membrane','Synapse','LTZone'))))

def collect(base):
    base.mkdir(exist_ok=True)
    names=sorted({row[1] for row in listing(base,'list') if selected(row[1])})
    names+=keys()
    assert len(set(names))==len(names)
    sha=hashlib.sha256(exe.read_bytes()).hexdigest()
    assert (base/'list/complete').read_text()==sha
    for name in names:
        d=base/name
        marker=d/'complete'
        if marker.is_file():
            assert marker.read_text()==sha
            continue
        make(d)
        observe(d,name,NMSDK_EDUCATION_DEFAULTS='1',NMSDK_EDUCATION_EXPORT=str(d/'factory.xml'))
        marker.write_text(sha)
        print(name,flush=True)
    return names,sha

def nested_cases(base,sha):
    from table2022_reset import setup_reset
    from lxml import etree
    from copy import deepcopy
    name='NPulseNeuronIaF'
    rootdir=base/'assembled'
    if not (rootdir/'Model_00.xml').is_file():setup_reset(rootdir,2000)
    cell=read(rootdir/'Model_00.xml').find('Model/Components/MC2_IaF')
    channel='Components/Soma1/Components/ExcChannel/Parameters/'
    fields=['UseContinuousReset','UseMidpointCurrent','TauM','Cm','VReset','SpikeThreshold','EL']
    original={key:float(cell.findtext(channel+key).replace(',','.')) for key in fields}
    records=[]
    for i,values in enumerate([(None,None),(0,1),(1,0),(1,None),(None,1)]):
        d=rootdir/str(i)
        if not (d/'complete').is_file():
            parent=etree.Element('Save')
            parent.append(deepcopy(cell))
            path=rootdir/'cell.xml'
            save(path,parent)
            prepare(d,name,path)
            for filename,val in zip(('Model_00.xml','Parameters_00.xml'),values):
                t=read(d/filename)
                p=t.find('Model/Components/Cell/'+channel+'UseContinuousReset')
                if val is None:p.getparent().remove(p)
                else:p.text=str(val)
                save(d/filename,t)
            observe(d,name,NMSDK_EDUCATION_LIFECYCLE=str(d))
            (d/'complete').write_text(sha)
        assert (d/'complete').read_text()==sha
        for stage,items in checked(d,name).items():
            for field in fields:
                kind,v=items[name+'.Soma1.ExcChannel',field]
                assert kind=='NPulseChannelIaFGrid'
                records.append([i,values[0],values[1],stage,field,v,sha])
                if field!='UseContinuousReset':assert float(v)==original[field],(i,stage,field,v)
    table(target+'/Nested','trial model parameters stage field value console_sha256',records)
    print([(r[0],r[3],r[5]) for r in records if r[4]=='UseContinuousReset' and r[3] in ['opened','ModelXML','Parameters','FirstStep','cycle3_FirstStep']])

def reset_cases(base,sha):
    name='NPulseChannelIaFGrid'
    path=base/name/'factory.xml'
    output=[]
    for field in ['UseContinuousReset','UseMidpointCurrent','SpikeThreshold','VReset','TauM','Cm']:
        a,b={'SpikeThreshold':(-.051,-.055),'VReset':(-.09,-.1),'TauM':(.004,.01),'Cm':(1e-9,2.5e-10)}.get(field,(0,1))
        for i,values in enumerate([(a,b),(b,a)]):
            d=base/'controls'/f'{field}-{i}'
            if not (d/'complete').is_file():
                prepare(d,name,path,{'Parameters/'+field:values})
                observe(d,name,NMSDK_EDUCATION_LIFECYCLE=str(d))
                (d/'complete').write_text(sha)
            assert (d/'complete').read_text()==sha
            for stage,items in checked(d,name).items():
                kind,v=items[name,field]
                assert float(v)==values[stage!='ModelXML'],(field,stage,v)
                output.append([field,*values,stage,v,sha])
    table(target+'/Reset-Overrides','property model parameters stage value console_sha256',output)

def tree(node,name):
    yield name,node.get('Class')
    for child in node.findall('Components/*'):
        yield from tree(child,name+'.'+child.tag)

def report(base,names,sha):
    neurons=set(keys())
    ignored={'Coord','ready','children','DebugSysEventsMask','Type','MaxCalculationDuration','CalculationDurationThreshold'}
    old={}
    for file in ('Factory-Lifecycle','Conductance-Lifecycle','Cable-Lifecycle'):
        with (root/'Parameters'/(file+'.csv')).open(encoding='utf-8-sig',newline='') as f:
            for r in csv.DictReader(f):
                if r.get('profile','factory')=='factory' and r['stage']=='Build':
                    old[r['component'],r['property']]=(r['class'],r['value'])
    allrows=io.StringIO()
    writer=csv.writer(allrows,lineterminator='\n')
    writer.writerow(['stage','component','class','property','value'])
    summary=[];deltas=[];children=[];differences=[];data={};live={};previous=[]
    for name in names:
        stages=trace(base/name/'trace.tsv')
        assert list(stages)==['constructor','Default','prototype','TakeObject','Build','Reset'],name
        for stage,items in stages.items():
            writer.writerows([stage,p,kind,k,v] for (p,k),(kind,v) in sorted(items.items()))
        current=stages['Build']
        data[name]=current
        if name in neurons:live.update(current)
        kind=current[name,'children'][0]
        counts=[]
        for a,b in zip(stages,list(stages)[1:]):
            changes=list(diff(stages[a],stages[b]))
            deltas.extend([name,a,b,*r] for r in changes)
            counts.append(sum(r[1] not in ignored for r in changes))
        summary.append([name,'neuron' if name in neurons else 'element',kind,len(current),
                        len({p for p,k in current}),*counts,sha])
    for change in diff(old,live):previous.append(change)
    print('registrations',len(names),'previous differences',len(previous),previous[:3])
    for name in sorted(neurons):
        nodes=dict(tree(read(base/name/'factory.xml')[0],name))
        current=data[name]
        assert set(nodes)=={p for p,k in current},(name,set(nodes)^{p for p,k in current})
        for path,registration in nodes.items():
            if path==name:continue
            kind=current[path,'children'][0]
            assert registration in data,(path,registration)
            ref=data[registration]
            assert ref[registration,'children'][0]==kind,(path,registration,kind)
            def fields(items,owner):
                return {('node',k):v for (p,k),v in items.items() if p==owner and k not in ignored}
            x,y=fields(ref,registration),fields(current,path)
            changes=list(diff(x,y))
            children.append([name,path,registration,kind,len(x),len(y),len(changes)])
            for _,prop,_,before,_,after in changes:
                differences.append([name,path,registration,kind,prop,before,after])
    table(target+'/Registrations','name family runtime_class fields nodes default_changes prototype_changes copy_changes build_changes reset_changes console_sha256',summary)
    table(target+'/Transitions','name before after component field before_class before_value after_class after_value',deltas)
    table(target+'/Before','component field before_class before_value after_class after_value',previous)
    table(target+'/Children','name path registration runtime_class separate_fields nested_fields changes',children)
    table(target+'/Differences','name path registration runtime_class field separate nested',differences)
    (root/target/'Stages.csv.gz').write_bytes(gzip.compress(allrows.getvalue().encode('utf-8'),mtime=0))
    print(len(children),len(differences),allrows.getvalue().count('\n')-1)

if __name__=='__main__':
    base=Path(sys.argv[1]).resolve()
    names,sha=collect(base)
    reset_cases(base,sha)
    nested_cases(base,sha)
    report(base,names,sha)
