"""Verify parameters against referenced MDL blocks, including duplicated instances."""
from sources import mdl
from campaign import root,Path,json,table,csv,hashlib
import math

def audit(base):
    with (root/'MATLAB/Sources.csv').open(encoding='utf-8-sig') as file:
        sha={r['model']:r['sha256'] for r in csv.DictReader(file)}
    def load(f):
        path=base/f
        assert hashlib.sha256(path.read_bytes()).hexdigest()==sha[f]
        return mdl(path)
    _,blocks,edges=load('NeuroModelerLibrary.mdl')
    rows=[];connections=[]
    for group in ['Pacemaker','Oscillation']:
        spec=json.loads((root/f'Experiments/{group}.json').read_text())
        _,diagram,links=load(spec['source'])
        names={n:(l,r.partition('/')[2]) for l,s,n,k,r,d in diagram if k=='Reference'}
        for b in spec['batches']:
            for c in b['cases']:
                cell=c['cell']
                line,path=names[cell]
                p=c['properties']
                feedback={dst for s,l,src,sp,dst,dp in edges if s==path and src=='LTZone' and sp=='1' and dp=='3'}
                assert len(feedback)==c['Ns']+p.get('DendriteFeedbackDepth',0)
                if group=='Oscillation':
                    aliases={other['id']:other['cell'] for other in b['cases']}
                    aliases['PGenerator']='Two-output Pulse Generator'
                    for src,site in zip(c['sources'],c['sites']):
                        port=site if site>0 else 4-site
                        edge,=[l for s,l,a,sp,z,dp in links if a.replace('\\n',' ')==aliases[src] and sp=='1' and z==cell and int(dp)==port]
                        connections.append([group,cell,edge,aliases[src],port,site])
                membranes=synapses=generators=0
                for l,s,n,k,r,d in blocks:
                    if s!=path:continue
                    if r.endswith('/Simple Membrane'):
                        membranes+=1
                        resistance=p.get('SomaResistance') if n=='Simple Membrane' else 0
                        fields=dict(ARm=resistance or p['MembraneResistance'],ERm=resistance or p['MembraneResistance'],
                                    ARFm=p['FeedbackResistance'],ERFm=p['FeedbackResistance'],
                                    ACm=p['MembraneCapacity'],ECm=p['MembraneCapacity'])
                    elif r.endswith('/Synapse'):
                        synapses+=1
                        fields=dict(ksi=p['InhibitionCoeff'],gamma=p['SynapseResistance'],SecretionTC=p['SecretionTC'],DecompositionTC=p['DissociationTC'])
                    elif r.endswith('/LTZone'):
                        generators+=1
                        fields=dict(T=p['ThresholdOn'],NM=c['Ns'],FB=p['FeedbackCoefficient'],IT=p['GeneratorTimeConstant'])
                    elif k=='Constant':
                        if n=='C1':value=1.
                        elif n=='C3':value=p['NegativeRestPotential']
                        elif int(n[1:])%2==1:value=p['NegativeRestPotential']+p.get('AdditionalSomaNegativeOffset',0.)
                        else:value=p['PositiveRestPotential']
                        fields=dict(Value=value)
                    else:continue
                    for key,value in fields.items():
                        actual=d[key] if key in d else '1' if key=='Value' else None
                        assert actual is not None and math.isclose(float(actual),value,rel_tol=1.e-14),(s,n,key,actual,value)
                        rows.append([group,cell,line,path,l,n,key,actual,value,key not in d,n in feedback])
                assert (membranes,synapses,generators)==(c['Ns']+c['Nd'],8,1)
    table('Parameters/Special-Masks','group instance scheme_line library_path library_line block key mdl_value expected_value implicit_default receives_feedback',rows)
    table('Parameters/Oscillation-Links','group instance scheme_line source port signed_site',connections)
    print(len(rows),'mask values,',len(connections),'external links')

if __name__=='__main__':audit(Path('.lab/NeuroMatlab'))
