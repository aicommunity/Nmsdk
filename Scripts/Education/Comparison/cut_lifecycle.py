"""Additional public parameter, all four registered variants, default and explicit override."""
from registry_lifecycle import (capture,checked,trace,prepare,observe,keys,exe,table,Path,hashlib,sys)
from catalog import rows

def run(base):
    sha=hashlib.sha256(exe.read_bytes()).hexdigest()
    field='LocateConductanceCuts'
    data=[];coverage=[]
    old=rows('Parameters/Factory-Lifecycle.csv')
    for key in keys():
        if not key.startswith('NArticleNeuron'):continue
        capture(base,key,sha)
        d=base/key
        factory=trace(d/'factory/trace.tsv')
        actual=checked(d/'project',key)
        for stage in ['prototype','TakeObject','Build','Reset']:
            prior={(r['component'],r['property']):(r['class'],r['value']) for r in old
                   if r['component']==key and r['stage']==stage and r['property']!=field}
            now=dict(factory[stage])
            assert now.pop((key,field))[1]=='0' and now==prior,(stage,key)
            coverage.append([key,stage,len(prior),len(factory[stage]),sha])
        def record(profile,stages):
            for s,values in stages.items():
                cls,v=values[key,field]
                data.append([s,key,cls,field,v,profile,sha])
                expected=int(profile=='override' and s!='ModelXML')
                assert int(v)==expected,(key,s,v)
        record('factory',factory)
        record('default',{'project_'+s:v for s,v in actual.items()})
        target=d/'override'
        prepare(target,key,d/'factory/factory.xml',{'Parameters/'+field:('0','1')})
        observe(target,key,NMSDK_EDUCATION_LIFECYCLE=str(target))
        record('override',checked(target,key))
    assert len(coverage)==16
    table('Parameters/Conductance-Lifecycle','stage component class property value profile console_sha256',data)
    table('Parameters/Conductance-Control','component stage old_fields fields console_sha256',coverage)
    print(len(data),'property observations and',len(coverage),'comparisons')
if __name__=='__main__':run(Path(sys.argv[1]).resolve())
