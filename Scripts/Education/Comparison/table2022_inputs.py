"""Audit the two XML parameter layers from the paired 64 kHz console runs."""
from table2022_common import folder,target,batches,cases,table,Path,sys,hz
from xml.etree import ElementTree as ET
import hashlib,gzip

def read_layers(work=None):
    records=[];files=[]
    dest=folder/'Inputs'
    if work:dest.mkdir(exist_ok=True)
    for b in batches:
        group=b['group']
        layers=[]
        for name in ['Model_00.xml','Parameters_00.xml']:
            path=dest/(group+'-'+name+'.gz')
            if work:
                a,z=[(work/group/i/name).read_bytes() for i in ('1','2')]
                assert a==z and b'OneDrive' not in a and b'Users' not in a
                path.write_bytes(gzip.compress(a,mtime=0))
            data=gzip.decompress(path.read_bytes())
            files.append([group,name,len(data),hashlib.sha256(data).hexdigest()])
            layers.append(ET.fromstring(data).find('Model/Components'))
        def read(path,keys):
            nodes=[r.find(path) for r in layers]
            left,right=[[float(n.findtext('Parameters/'+key)) for key in keys] for n in nodes]
            assert left==right
            return nodes[0].get('Class'),left
        for profile,c in cases(b):
            tag=profile+'_'+c['id']
            kind,ref=read(tag,['Ns','Nd','Nsyn','Mode','Gain','UsePresynapticInhibition','InhibitionCoeff'])
            assert kind=='NArticleNeuron'
            assert ref==[c[k] for k in ['Ns','Nd','Nsyn','Mode','Gain']]+[int(profile.startswith('C3')),1]
            site='Dendrite1_'+str(c['Nd']) if c['Nd'] else 'Soma1'
            for prefix in 'NBMT':
                cell=prefix+tag
                cls=layers[0].find(cell).get('Class')
                for i in range(1,c['Nsyn']+1):
                    path=cell+'/Components/'+site+'/Components/ExcSynapse'+str(i)
                    syn,values=read(path,['Resistance','UsePresynapticInhibition','InhibitionCoeff',
                                          'UseClippedInhibition','SecretionTC','DissociationTC'])
                    assert values==[2e7/ref[4],ref[5],1,1,.001,.005]
                    assert (syn=='NPulseSynapseMidpoint')==(prefix in 'MT')
                    records.append([group,profile,c['id'],hz,cell,cls,site,i,syn,*ref,*values])
    return records,files

if __name__=='__main__':
    records,files=read_layers(Path(sys.argv[1]) if len(sys.argv)>1 else None)
    table(target+'/Inputs','group profile case Hz cell native site index synapse Ns Nd Nsyn Mode Gain ref_inhibition ref_coeff Resistance inhibition coeff clipped SecretionTC DissociationTC',records)
    table(target+'/InputFiles','group name bytes sha256',files)
    print(len(records),len(files))
