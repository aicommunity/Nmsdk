"""Isolated test copies of CSNMMethods using the two integrated channels."""
from rest_outputs import project,read,save,setp,os,execute,Path,sys,sha
from native import xml
from copy import deepcopy

base=Path('.lab/channel-study')
cases=['constant','change','limits','ports','average','inhibition']
additional=['legacy','mixed','mixedavg']
def prepare(folder,mode,modern=False):
    project(folder,2000,'original')
    for f in ('Model_00.xml','Parameters_00.xml'):
        doc=read(folder/f)
        comp=doc.find('Model/Components')
        links=doc.find('Model/Links')
        second=deepcopy(comp.find('PGenerator'))
        second.tag='Late'
        setp(second,Delay=.002)
        comp.insert(1,second)
        comp.set('Size',str(len(comp)))
        # Retain exactly the same neuron and generator defaults on both paths.
        item=deepcopy(comp.find('Sequential'))
        item.tag='Midpoint'
        comp.replace(comp.find('Midpoint'),item)
        def connect(origin,port,dest,key):
            if links is None:return
            link=next((x for x in links if x.findtext('Item')==origin and x.find('Item').get('Name')==port),None)
            if link is None:
                link=xml.SubElement(links,'elem',Type='ULink')
                xml.SubElement(link,'Item',Type='ULinkSide',Name=port,Index='-1').text=origin
            xml.SubElement(link,'Connector',Type='ULinkSide',Name=key,Index='-1').text=dest
        for cell,cls in [('Sequential','NPSynExcChannel'),('Midpoint','NCSynExcChannel')]:
            mem=comp.find(cell+'/Components/Dendrite1_1')
            channel=mem.find('Components/ExcChannel')
            setp(mem,ExcChannelClassName=cls,ResetAvailable=False)
            channel.set('Class',cls)
            setp(channel,PulseAmplitude=1.,SecretionTC=.001,DissociationTC=.005,SynapseResistance=2.e7,
                 InhibitionCoeff=2. if mode=='inhibition' else 0.,UseAverageSynapsis=mode in ('average','mixedavg'))
            if modern and mode!='legacy':setp(channel,SynapticInputMode=2 if mode in ('ports','mixed','mixedavg') else 1)
            addr=cell+'.Dendrite1_1.'
            connect('Late','Output',addr+'InhSynapse1','Input')
            if mode.startswith('mixed'):
                connect('Late','Output',addr+'ExcChannel','SynapticInputs')
            elif mode!='ports':
                for syn in ('ExcSynapse1','InhSynapse1'):
                    connect(addr+syn,'OutInCopy',addr+'ExcChannel','ChannelInputs')
        if links is not None:links.set('Size',str(len(links)))
        save(folder/f,doc)

def run(version,program,dest,scenarios):
    for rep in [1,2]:
        for case in scenarios:
            d=(dest/version/str(rep)/case).resolve()
            prepare(d,case,version=='Final')
            env=dict(os.environ,NMSDK_EDUCATION_PROBE=str(d/'timing.tsv'),
                     NMSDK_EDUCATION_HZ='2000',NMSDK_EDUCATION_SYNCHANNEL=case)
            execute(program.resolve(),d,[],d/'console.log',env)
            assert not any(line.startswith(b'E') for line in (d/'console.log').read_bytes().splitlines())
            (d/'program.sha256').write_text(sha(program.read_bytes()))
            data=(d/'timing.tsv').read_bytes()
            if rep==2:assert data==(dest/version/'1'/case/'timing.tsv').read_bytes()
            print(version,rep,case,sha(data)[:12],flush=True)

if __name__=='__main__':run(sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4:] or cases+(additional if sys.argv[1]=='Final' else []))
