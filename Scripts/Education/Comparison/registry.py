"""Inspect registered neuron factories in separate sequential console processes."""
from campaign import assemble,execute,exe,table,root,csv,Path,os,sys,hashlib
import re

def capture(d,name):
    folder=d/name
    out=folder/'factory.tsv'
    if not (folder/'complete').is_file():
        assemble(folder,'Inspect',2000,[dict(id='Cell',Ns=1,Nd=0,Nsyn=1,Mode=1,Gain=1)])
        env=dict(os.environ,NMSDK_EDUCATION_PROBE=str(out),NMSDK_EDUCATION_HZ='2000',
                 NMSDK_EDUCATION_CLASS=name)
        execute(exe,folder,[],folder/'console.log',env)
        (folder/'complete').write_text(hashlib.sha256(exe.read_bytes()).hexdigest())
    lines=out.read_text(encoding='cp1251').splitlines()
    rows=list(csv.reader(lines,delimiter='\t',quoting=csv.QUOTE_NONE))
    assert rows[0]==['stage','component','class','property','value'] and all(len(r)==5 for r in rows)
    return rows[1:]

def run(d):
    d.mkdir(exist_ok=True,parents=True)
    names=sorted({r[1] for r in capture(d,'list') if re.search('neuron|renshowcell|grid$|midpoint$|^NPulseRestSource$',r[1],re.I)})
    print('Registered matches:',len(names),' '.join(names),flush=True)
    for name in names:
        if not re.fullmatch(r'N\w+',name) or re.search('Layer|Group|Learner|Trainer|Generator|Membrane|Channel|Midpoint|Grid|RestSource',name):continue
        print(name,flush=True)
        capture(d,name)

def report(d):
    from collections import defaultdict,Counter
    sha=hashlib.sha256(exe.read_bytes()).hexdigest()
    trees=[];measurements=[];deltas=[];items=[];sums=[]
    for p in sorted(d.glob('*/complete')):
        assert p.read_text()==sha,p
        name=p.parent.name
        if name=='list':continue
        stages=defaultdict(dict)
        for stage,component,kind,key,v in capture(d,name):
            head,_,path=component.partition('.')
            kind=kind.removeprefix('class NMSDK::')
            assert head==name and (path,key) not in stages[stage],(name,stage,path,key)
            stages[stage][path,key]=(kind,v)
            measurements.append([stage,component,kind,key,v])
        assert list(stages)[-3:]==['TakeObject','Build','Reset']
        for left,right in zip(stages,list(stages)[1:]):
            a,b=stages[left],stages[right]
            c=Counter()
            for k in sorted(a.keys()|b.keys()):
                if a.get(k)==b.get(k):continue
                label='added' if k not in a else 'removed' if k not in b else 'class' if a[k][0]!=b[k][0] else 'value'
                deltas.append([name,left,right,*k,label,*a.get(k,('','')),*b.get(k,('',''))])
                c[label]+=1
            sums.append([name,left,right,len(a),len(b),c['added'],c['removed'],c['class'],c['value']])
        nodes={path:kind for (path,k),(kind,v) in stages['Build'].items() if k=='children'}
        def count(regex):return sum(bool(re.fullmatch(regex,key.split('.')[-1])) for key in nodes)
        items.append([name,nodes[''],count('Soma[0-9]+'),count('Dendrite[0-9]+_[0-9]+'),
                      count('ExcSynapse[0-9]+'),count('InhSynapse[0-9]+'),nodes.get('LTZone',''),
                      nodes.get('Soma1.ExcChannel',''),nodes.get('Soma1.ExcSynapse1',''),
                      'Build',' '.join(k for k in nodes if k and '.' not in k)])
        trees.extend([[name,key,kind] for key,kind in nodes.items()])
    assert len(items)>=50
    compiled={(component,key):value for stage,component,kind,key,value in measurements if stage=='Build'}
    fields=[('', 'NumSomaMembraneParts NumDendriteMembranePartsVec MembraneClassName LTMembraneClassName'),
            ('.Soma1.ExcChannel','Resistance Capacity FBResistance'),
            ('.Soma1.ExcSynapse1','Resistance SecretionTC DissociationTC UsePresynapticInhibition InhibitionCoeff UseClippedInhibition'),
            ('.LTZone','Threshold ThresholdOff UseAveragePotential UseSpikeStabilizer TimeConstant')]
    keys=[(suffix,k) for suffix,names in fields for k in names.split()]
    table('Native-PulseLib/Factory-Settings','registration '+' '.join((s+'.'+k).lstrip('.') for s,k in keys),
          [[name]+[compiled.get((name+s,k),'') for s,k in keys] for name,*rest in items])
    table('Parameters/Factory-Lifecycle','stage component class property value',measurements)
    table('Parameters/Factory-Changes','registration before after path property change previous_class previous_value current_class current_value',deltas)
    table('Parameters/Factory-Summary','registration before after previous_fields current_fields added removed class_changes value_changes',sums)
    names=sorted({r[1] for r in capture(d,'list') if re.search('neuron|renshowcell|grid$|midpoint$|^NPulseRestSource$',r[1],re.I)})
    included={r[0] for r in items}
    table('Native-PulseLib/Registry','name built console_sha256',[[n,n in included,sha] for n in names])
    for n in names:
        if n not in included:items.append([n]+['']*8+['registry only',''])
    cpp=Path('Libraries/Nmsdk-PulseLib/Core/NPulseLibrary.cpp').read_text(encoding='utf8',errors='replace')
    for n in sorted(set(re.findall(r'UploadClass\("([^"]+)',cpp))-set(names)):
        if re.search('neuron|renshowcell',n,re.I):items.append([n]+['']*8+['source only',''])
    assert any(r[1]=='NArticleNeuron' and r[3]=='Ns' for r in measurements)
    assert sum(n.startswith('NSPNeuronGenPreinh') for n in included)==15
    assert sum(n.endswith(('Motoneuron','RenshowCell')) for n in included)==10
    table('Native-PulseLib/Model-Variants','registration class named_soma dendrite_parts exc_synapses inh_synapses generator exc_channel exc_synapse evidence children',sorted(items))
    table('Native-PulseLib/Component-Tree','registration path runtime_class',trees)
    print(len(names),len(included),len(trees),len(measurements),len(deltas))

if __name__=='__main__':
    folder=Path(sys.argv[1]).resolve()
    run(folder)
    report(folder)
