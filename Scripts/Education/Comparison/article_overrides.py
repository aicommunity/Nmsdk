"""One XML override per project, all public properties and registered article prototypes."""
import gzip
import json
from native import samples, xml
import hashlib
import sys
from pathlib import Path
from article_prototypes import names, generate
from registry_lifecycle import make, checked, exe, observe, prepare, read, save, table


def example(field, initial):
    # Use the same linear geometry for all registrations to permit either
    # soma and dendrite feedback. Empty site and mask vectors allow changing Nsyn.
    fixed = dict(Ns=3, Nd=3, Nsyn=2, Mode=1, ModelVariant=1, IntegrationMethod=1,
                 Substeps=2, DendriteFeedbackDepth=1, MaskInhibitionCoefficients='0.875',
                 SynapseSites='-2', AdditionalSomaNegativeOffset=-0.0125,
                 DendriteCapacity=1.25e-9, SomaResistance=12500000, IaFRestCurrent=1.25e-11)
    if field in fixed:
        return str(fixed[field])
    if field in ('UseAveragePotential','UsePresynapticInhibition','UseGeneratorInertia',
                 'EnableSpikeGeneration','ZeroInitialChannels','UseInitialPotential',
                 'LocateConductanceCuts','LocateEvents'):
        return str(1-int(initial))
    return str(float(initial)*1.0625)


def connect(folder):
    for name in ('Model_00.xml','Parameters_00.xml'):
        path = folder/name
        doc = read(path)
        components = doc.find('Model/Components')
        generator = read(samples/'Article2022/Fig5'/name).find('Model/Components/PGenerator')
        generator.find('Parameters/Delay').text = '0'
        components.insert(0,generator)
        components.set('Size','2')
        if name=='Model_00.xml':
            links = doc.find('Model/Links')
            assert len(links)==0
            edge = xml.SubElement(links,'elem',Type='ULink')
            xml.SubElement(edge,'Item',Type='ULinkSide',Name='Output',Index='-1').text='PGenerator'
            xml.SubElement(edge,'Connector',Type='ULinkSide',Name='Input',Index='-1').text='Cell'
            links.set('Size','1')
        save(path,doc)


def run(base):
    sha = hashlib.sha256(exe.read_bytes()).hexdigest()
    prototypes = list(generate())
    common = {r[0]:r[2] for r in prototypes}
    common.update(Ns='2',Nd='2',UsePresynapticInhibition='1')
    report = []
    for i, key in enumerate(names):
        parent = base/key
        factory = parent/'factory/factory.xml'
        if not factory.exists():
            make(factory.parent)
            observe(factory.parent,key,NMSDK_EDUCATION_DEFAULTS='1',NMSDK_EDUCATION_EXPORT=str(factory))
            (factory.parent/'binary').write_text(sha)
        assert (factory.parent/'binary').read_text()==sha
        for field in ['factory',*common]:
            default = field=='factory'
            values = {r[0]:r[i+2] for r in prototypes} if default else common
            initial = values.get(field,'')
            target = parent/('set-'+field)
            replacement = '' if default else example(field,initial)
            assert default or replacement!=initial,field
            marker = target/'verified'
            if not marker.exists():
                prepare(target,key,factory,{'Parameters/'+k:(v,replacement if k==field else v)
                                           for k,v in values.items()})
                if field in ('SynapseSites','MaskInhibitionCoefficients'):
                    path = target/'Parameters_00.xml'
                    doc = read(path)
                    doc.find('Model/Components/Cell/Parameters/'+field).set('Size','1')
                    save(path,doc)
                connect(target)
                observe(target,key,NMSDK_EDUCATION_LIFECYCLE=str(target))
            else:
                assert marker.read_text()==sha
            stages = checked(target,key)
            for stage,actual in stages.items():
                if stage.endswith(('Reset','FirstStep')):
                    assert actual[key,'ready'][1]=='1',(key,field,stage)
                for k,v in values.items():
                    expected = replacement if k==field and stage!='ModelXML' else v
                    found = actual[key,k][1]
                    assert found==expected or (found and expected and float(found)==float(expected)), (
                        key,field,stage,k,found,expected)
            if not default:
                assert stages['Parameters'][key,'ready'][1]=='0',(key,field)
            marker.write_text(sha)
            if default:
                continue
            report.append([key,field,initial,replacement,*[a[key,field][1] for a in stages.values()],
                           len(common)-1,hashlib.sha256((target/'trace.tsv').read_bytes()).hexdigest(),sha])
        print(key,len(report),flush=True)
    traces = {}
    projects = {}
    for key in names:
        for field in ['factory',*common]:
            d = base/key/('set-'+field)
            traces[key+'/'+field] = (d/'trace.tsv').read_bytes().decode('cp1251')
            for file in ['Model_00.xml','Parameters_00.xml']+[
                    prefix+f for prefix in ('','cycle1_','cycle2_') for f in ('saved.xml','parameters.xml')]:
                projects[key+'/'+field+'/'+file] = (d/file).read_bytes().decode('cp1251')
    from campaign import root
    (root/'Reference-Neuron/Override-XML.json.gz').write_bytes(
        gzip.compress(json.dumps(projects,ensure_ascii=False).encode(),mtime=0))
    (root/'Reference-Neuron/Overrides.json.gz').write_bytes(
        gzip.compress(json.dumps(traces,ensure_ascii=False).encode(),mtime=0))
    table('Reference-Neuron/Overrides','prototype property baseline requested '+' '.join(stages)
          +' unchanged_neighbors trace_sha256 console_sha256',report)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    run(Path(sys.argv[1]).resolve())
