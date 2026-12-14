"""Vary one public property per project. Compare XML layers and repeat serializations."""
from registry_lifecycle import prepare,observe,checked,Path,sys,read,save,table,hashlib,exe

def cases():
    for k,a,b in [('IaFTauM',.008,.01),('IaFCm',1e-9,250e-12),('SynapseResistance',86e6,20e6),
                  ('MembraneCapacity',250e-12,1e-9),('FeedbackResistance',1e8,1e7),
                  ('GeneratorTimeConstant',.00144,.005),('ThresholdOn',-.052,-.055)]:
        yield 'NArticleNeuron','',k,a,b,None,False
    for k,a,b in [('TauM',.008,.01),('Cm',1e-9,250e-12)]:
        yield 'NPulseNeuronIaF','Soma1.ExcChannel',k,a,b,None,False
    for key in ('NSPNeuronBio','NSPNeuronBio2'):
        yield key,'Soma1.ExcChannel','FBResistance',1e8,1e7,None,False
        yield key,'Soma1.ExcChannel','Capacity',250e-12,1e-9,None,False
        yield key,'Soma1.ExcSynapse1','Resistance',86e6,20e6,None,False
        yield key,'Soma1.ExcSynapse1','SecretionTC',.003,.001,None,False
        yield key,'Soma1.ExcSynapse1','DissociationTC',.007,.005,None,False
    for flag in (0,1):
        for reverse in (False,True):
            yield 'NPNeuron','LTZone','TimeConstant',.003,.005,flag,reverse

    yield 'NSimpleAfferentNeuron','LTZone.PGenerator','PulseLength',.002,.004,None,False

def run(base,out):
    records=[]
    sha=hashlib.sha256(exe.read_bytes()).hexdigest()
    for i,(key,child,field,a,b,flag,reverse) in enumerate(cases(),1):
        src=base/key
        assert (src/'complete').read_text()==sha
        path=src/'factory/factory.xml'
        dest=out/str(i)
        prefix=''.join('Components/'+n+'/' for n in child.split('.') if n)+'Parameters/'
        props={prefix+field:(a,b)}
        if flag is not None:props[prefix+'UseSpikeStabilizer']=(flag,flag)
        if not (dest/'complete').is_file():
            prepare(dest,key,path,props)
            if flag is not None:
                for file in ('Model_00.xml','Parameters_00.xml'):
                    xml=read(dest/file)
                    params=xml.find('Model/Components/Cell/'+prefix.rstrip('/'))
                    p=params.find('UseSpikeStabilizer')
                    params.remove(p)
                    params.insert(params.index(params.find(field))+(0 if reverse else 1),p)
                    save(dest/file,xml)
            print(i,key,field,flag,reverse,flush=True)
            observe(dest,key,NMSDK_EDUCATION_LIFECYCLE=str(dest))
            (dest/'complete').write_text(sha)
        assert (dest/'complete').read_text()==sha
        s=checked(dest,key)
        component=key+('.'+child if child else '')
        stages=['opened','ModelXML','Parameters','Build','Reset','FirstStep']+[f'cycle{j}_FirstStep' for j in range(1,4)]
        observed=[float(s[stage][component,field][1]) for stage in stages]
        if flag is not None:
            assert all(int(s[stage][component,'UseSpikeStabilizer'][1])==flag for stage in stages)
        assert observed==[b,a]+[b]*7,(i,observed)
        for j in range(1,4):
            assert float(s[f'cycle{j}_ModelXML'][component,field][1])==b
        records.append([i,component,field,a,b,flag,('flag_first' if reverse else 'flag_last') if flag is not None else '',*observed])
        print(i,observed,flush=True)
    table('Parameters/Lifecycle-Overrides','case component property XML_requested Parameters_requested stabilizer order '+' '.join(stages),records)

if __name__=='__main__':run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
