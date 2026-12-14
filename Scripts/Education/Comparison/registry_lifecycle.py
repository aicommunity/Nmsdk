"""Follow the public properties of each factory neuron through an isolated project."""
from campaign import groups,project,read,save,Path,exe,execute,hashlib,table,root,csv,os,sys
from collections import defaultdict
import gzip, io

def keys():
    with (root/'Native-PulseLib/Registry.csv').open(encoding='utf-8-sig') as f:
        return [r['name'] for r in csv.DictReader(f) if r['built']=='True']

def make(d):
    groups['Lifecycle']=[('Cell',1,0,1,1,1)]
    project(d,'Lifecycle',2000)
    ini=d/'project.ini'
    ini.write_bytes(ini.read_bytes().replace(b'<DebugModeFlag>1',b'<DebugModeFlag>0')
                    .replace(b'<CalculationMode>1',b'<CalculationMode>3'))

def observe(d,key,**kwargs):
    env=dict(os.environ,NMSDK_EDUCATION_CLASS=key,NMSDK_EDUCATION_HZ='2000',
             NMSDK_EDUCATION_PROBE=str(d/'trace.tsv'),**kwargs)
    execute(exe,d,[],d/'console.log',env)

def prepare(d,key,path,overrides=None):
    make(d)
    for i,fn in enumerate(('Model_00.xml','Parameters_00.xml')):
        model=read(d/fn)
        comp=model.find('Model/Components')
        comp.clear()
        source=read(path)[0]
        assert source.get('Class')==key
        source.tag='Cell'
        links=model.find('Model/Links')
        internal=source.find('Links')
        if internal is not None:source.remove(internal)
        if links is not None:
            del links[:]
            if internal is not None:
                for edge in list(internal):
                    for end in edge:end.text='Cell.'+end.text
                    links.append(edge)
            links.set('Size',str(len(links)))
        source.find('Parameters/Coord').text=f'{18+i} 4 1'
        for prop,values in (overrides or {}).items():
            node=source.find(prop)
            assert node is not None,prop
            node.text=str(values[i])
        comp.append(source)
        comp.set('Size','1')
        save(d/fn,model)

def capture(base,key,sha):
    folder=base/key
    if (folder/'complete').is_file():
        assert (folder/'complete').read_text()==sha
        return
    print(key,flush=True)
    src=folder/'factory'
    make(src)
    path=src/'factory.xml'
    observe(src,key,NMSDK_EDUCATION_DEFAULTS='1',NMSDK_EDUCATION_EXPORT=str(path))
    d=folder/'project'
    prepare(d,key,path)
    observe(d,key,NMSDK_EDUCATION_LIFECYCLE=str(d))
    (folder/'complete').write_text(sha)

def trace(path):
    rows=csv.reader(path.read_text(encoding='cp1251').splitlines(),delimiter='\t',quoting=csv.QUOTE_NONE)
    assert next(rows)==['stage','component','class','property','value']
    stages=defaultdict(dict)
    for step,component,kind,field,value in rows:
        kind=kind.removeprefix('class NMSDK::')
        assert (component,field) not in stages[step]
        stages[step][component,field]=(kind,value)
    return stages

def diff(a,b):
    for k in sorted(a.keys()|b.keys()):
        if a.get(k)!=b.get(k):
            yield (*k,*a.get(k,('','')),*b.get(k,('','')))

def checked(path,key):
    s=trace(path/'trace.tsv')
    steps=['ModelXML','Parameters','Build','Reset','FirstStep']
    assert list(s)==['opened']+[(f'cycle{i}_' if i else '')+stage for i in range(4) for stage in steps]
    for stage,values in s.items():
        t=float(values.pop(('Model','time_s'))[1])
        assert t==(.0005 if stage.endswith('FirstStep') else 0),(key,stage,t)
        assert values[key,'Coord'][1]==('18 4 1' if stage=='ModelXML' else '19 4 1'),(key,stage)
    return s

def compare(base,sha):
    old=defaultdict(dict)
    with (root/'Parameters/Factory-Lifecycle.csv').open(encoding='utf-8-sig',newline='') as f:
        for stage,component,kind,field,value in list(csv.reader(f))[1:]:
            old[component.partition('.')[0],stage][component,field]=(kind,value)
    for name in ['Conductance-Lifecycle.csv','Cable-Lifecycle.csv']:
        extra=root/'Parameters'/name
        if not extra.exists():continue
        with extra.open(encoding='utf-8-sig',newline='') as f:
            for r in csv.DictReader(f):
                key=r['component'].partition('.')[0],r['stage']
                if r['profile']!='factory' or key not in old:continue
                pair=r['component'],r['property']
                value=r['class'],r['value']
                assert old[key].setdefault(pair,value)==value
    summary=[];deltas=[];counts=[];values=io.StringIO()
    out=csv.writer(values,lineterminator='\n')
    out.writerow(['stage','component','class','property','value'])
    for key in keys():
        folder=base/key
        assert (folder/'complete').read_text()==sha
        factory=trace(folder/'factory/trace.tsv')
        stages=checked(folder/'project',key)
        for stage in ('prototype','TakeObject','Build','Reset'):
            before=old.pop((key,stage))
            assert factory[stage]==before,(key,stage,list(diff(before,factory[stage]))[:3])
        data={**{('factory'+s if s in ('Build','Reset') else s):r for s,r in factory.items()},**stages}
        for stage,fields in data.items():
            out.writerows([stage,c,kind,k,v] for (c,k),(kind,v) in sorted(fields.items()))
        order=[s for s in data if s!='opened']
        for left,right in list(zip(order,order[1:]))+[('opened','Reset'),('factoryReset','FirstStep')]+[
                ('FirstStep',f'cycle{i}_FirstStep') for i in range(1,4)]:
            a,b=data[left],data[right]
            changes=list(diff(a,b))
            deltas.extend([key,left,right,*r] for r in changes)
            counts.append([key,left,right,len(a),len(b),len(changes),
                           sum(r[1] not in ('ready','children','Coord') for r in changes)])
        first=data['FirstStep']
        stable=sum(first==data[f'cycle{i}_FirstStep'] for i in range(1,4))
        assert data['opened']==data['Reset'],key
        assert not [r for r in diff(data['factoryReset'],data['Reset']) if r[1] not in ('ready','Coord')],key
        previous=None
        for i in range(4):
            prefix=f'cycle{i}_' if i else ''
            if i:
                for stage in ('ModelXML','Parameters','Build','Reset'):
                    assert data[prefix+stage]==previous,(key,prefix,stage)
            reset=data[prefix+'Reset']
            previous=data[prefix+'FirstStep']
            for component,prop,_,_,_,value in diff(reset,previous):
                if (component,prop)==('NSimpleAfferentNeuron.LTZone.PGenerator','AvgInterval'):
                    assert i==0 and value==reset[key+'.LTZone','AvgInterval'][1]=='1'
                    continue
                assert (component,prop)==('NPulseNeuronIaFStdp.Soma1.ExcSynapse1','Weight')
                trainer=component+'.Trainer'
                assert float(reset[trainer,'WMin'][1])<=float(value)<=float(reset[trainer,'WMax'][1])
        summary.append([key,first[key,'children'][0],sum(k=='children' for c,k in first),len(first),
                        sum(k not in ('children','ready','TimeStep') for c,k in first),
                        sum(k=='ready' and v!='1' for (c,k),(_,v) in first.items()),
                        sum(k not in ('ready','Coord') for c,k,*rest in diff(data['factoryReset'],first)),
                        stable,sha])
    assert not old and len(summary)==67
    table('Parameters/Lifecycle-Summary','registration class nodes fields public_except_TimeStep not_ready changed_except_ready_coord stable_cycles console_sha256',summary)
    table('Parameters/Lifecycle-Transitions','registration before after fields_before fields_after changes changes_except_coord_ready_children',counts)
    table('Parameters/Lifecycle-Delta','registration before after component field before_class before_value after_class after_value',deltas)
    (root/'Parameters/Lifecycle.csv.gz').write_bytes(gzip.compress(values.getvalue().encode('utf-8'),mtime=0))
    print(len(summary),'registrations',len(deltas),'changes',values.getvalue().count('\n')-1,'records')
    assert all(r[-2]==3 for r in summary if r[0]!='NPulseNeuronIaFStdp')

if __name__=='__main__':
    base=Path(sys.argv[1]).resolve()
    sha=hashlib.sha256(exe.read_bytes()).hexdigest()
    for key in sys.argv[2:] or keys():capture(base,key,sha)
    if not sys.argv[2:]:compare(base,sha)
