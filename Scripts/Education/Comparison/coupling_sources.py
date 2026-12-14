"""Trace external and internal links back to a checked copy of the N02 library."""
from sources import mdl
from campaign import Path,root,table,csv,hashlib,json
from coupling import protocol

def run(base):
    with (root/'MATLAB/Sources.csv').open(encoding='utf-8-sig') as file:
        sha={r['model']:r['sha256'] for r in csv.DictReader(file)}
    def load(f):
        path=base/f
        assert hashlib.sha256(path.read_bytes()).hexdigest()==sha[f]
        return mdl(path)
    library='NeuroModelerLibrary.mdl'
    _,blocks,edges=load(library)
    masks=[];links=[]
    for b in json.loads(protocol.read_text())['batches']:
        name='PotentialDependentChannels' if b['source']=='014' else 'ChemicalVersusElectricSynapse'
        f,=[k for k in sha if k.startswith('N02 ') and k.endswith('/'+name+'.mdl')]
        _,main,wires=load(f)
        for c in b['cases']:
            (line,path),=[(l,r.partition('/')[2]) for l,s,n,k,r,d in main if n==c['cell']]
            paths=[path]
            if c['id']=='Multi':paths.append('Neuron Elements/Multistate Membrane')
            p=c['properties']
            for l,s,n,k,r,d in blocks:
                if s not in paths:continue
                if r.endswith('/Simple Membrane'):
                    params=dict(ARm=p['MembraneResistance'],ERm=p['MembraneResistance'],ARFm=p['FeedbackResistance'],
                        ERFm=p['FeedbackResistance'],ACm=p['MembraneCapacity'],ECm=p['MembraneCapacity'])
                elif r.endswith('/Synapse'):
                    params=dict(ksi=p['InhibitionCoeff'],gamma=p['SynapseResistance'],
                                SecretionTC=p['SecretionTC'],DecompositionTC=p['DissociationTC'])
                elif r.endswith('/LTZone'):
                    params=dict(NM=c['Ns'],FB=p['FeedbackCoefficient'],IT=p['GeneratorTimeConstant'],T=p['ThresholdOn'])
                elif k=='Gain':params=dict(Gain=.5)
                elif k=='Constant':params=dict(Value=-1 if n=='C3' else 1)
                else:continue
                for field,value in params.items():
                    actual=d[field] if field in d else '1' if field=='Value' else None
                    assert actual is not None and float(actual)==value,(s,n,field,actual,value)
                    masks.append([b['source'],c['id'],line,s,l,n,field,actual,value,field not in d])
            for s,l,a,sp,z,dp in edges:
                if s in paths and a and z:links.append([b['source'],c['id'],library,s,l,a,sp,z,dp])
            for s,l,a,sp,z,dp in wires:
                if z==c['cell']:links.append([b['source'],c['id'],f,name,l,a.replace('\\n',' '),sp,z,dp])
    table('Parameters/Coupling-Masks','series id scheme_line path library_line block key mdl_value expected_value implicit_default',masks)
    table('Parameters/Coupling-Links','series id file system line source output target input',links)
    print(len(masks),'settings,',len(links),'edges')

if __name__=='__main__':run(Path('.lab/NeuroMatlab'))
