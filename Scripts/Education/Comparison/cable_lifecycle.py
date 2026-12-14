"""Check the new switch on both registered cable neurons and all three reopens."""
from registry_lifecycle import capture,trace,checked,prepare,observe,Path,exe,hashlib,table,root,csv,sys

def lifecycle(base):
    base.mkdir()
    sha=hashlib.sha256(exe.read_bytes()).hexdigest()
    result=[]
    for key in ['NPulseNeuronCable','NPulseNeuronCableMulti']:
        capture(base,key,sha)
        folder=base/key
        factory=trace(folder/'factory/trace.tsv')
        old={stage:{} for stage in ['prototype','TakeObject','Build','Reset']}
        with (root/'Parameters/Factory-Lifecycle.csv').open(encoding='utf-8-sig',newline='') as f:
            for stage,c,kind,field,v in list(csv.reader(f))[1:]:
                if c.partition('.')[0]==key and stage in old:old[stage][c,field]=(kind,v)
        for stage,values in old.items():
            prior={k:v for k,v in factory[stage].items() if k[1]!='ContinuousCable'}
            assert values==prior,(stage,set(values.items())^set(prior.items()))
        alt=folder/'override'
        prepare(alt,key,folder/'factory/factory.xml',
                {'Components/Soma1/Components/ExcChannel/Parameters/ContinuousCable':(0,1)})
        observe(alt,key,NMSDK_EDUCATION_LIFECYCLE=str(alt))
        for profile,data in [('factory',factory),('default',checked(folder/'project',key)),('override',checked(alt,key))]:
            for stage,items in data.items():
                flags=[(k,v) for k,v in items.items() if k[1]=='ContinuousCable']
                if stage in ['constructor','Default'] and not flags:continue
                assert len(flags)==1,(key,profile,stage,flags)
                (component,prop),(kind,val)=flags[0]
                assert component==key+'.Soma1.ExcChannel'
                assert int(val)==int(profile=='override' and stage!='ModelXML'),(profile,stage,val)
                result.append([profile,stage,component,kind,prop,val,sha])
    table('Parameters/Cable-Lifecycle','profile stage component class property value console_sha256',result)
if __name__=='__main__':lifecycle(Path(sys.argv[1]).resolve())
