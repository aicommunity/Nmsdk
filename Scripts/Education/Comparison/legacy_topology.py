"""Trace author connections rather than matching cell and synapse suffixes."""
from sources import mdl,write
from pathlib import Path
import json,re,sys

def extract(base):
    lib=base/'NeuroModelerLibrary.mdl'
    _,blocks,edges=mdl(lib)
    s=lib.read_text(encoding='latin1').splitlines()
    assert '"UseKsi"' in s[19526] and '"on"' in s[19528]
    size=json.loads(Path('Docs/Audit/Neuron-Models-Comparison/Experiments/size-2015.json').read_text())
    out=[]
    _,cells,lines=mdl(next(base.rglob('MultiSizeCells.mdl')))
    for c in size['batches'][0]['cases']:
        n=c['Ns'];p=c['properties']
        name='Size'+('' if n==1 else str(n))+' Cell'
        path='Sized Cells/'+name
        assert any(k==name and ref=='NeuroModelerLibrary/'+path for i,syst,k,typ,ref,d in cells)
        params={k:(i,d) for i,system,k,typ,ref,d in blocks if system==path}
        links=[(a,b,q)for syst,i,a,port,b,q in edges if syst==path]
        ltline,lt=params['LTZone']
        assert (int(lt['NM']),float(lt['T']),float(lt['IT']),float(lt['FB']))==(
            n,p['ThresholdOn'],p['GeneratorTimeConstant'],p['FeedbackCoefficient'])
        for port in range(1,5):
            gen,output,=next((a.replace('\\n',' '),m) for sys,i,a,m,b,q in lines if not sys and b==name and q==str(port))
            pulse=next(d for i,ss,k,t,r,d in cells if not ss and k==gen)
            site='Stimulate'+str(port)
            syn,=[b for a,b,q in links if a==site]
            mem,=[b for a,b,q in links if a==syn]
            pos=4-port
            assert mem=='Simple Membrane'+(str(pos) if pos else '')
            sl,mask=params[syn];ml,body=params[mem]
            assert mask.get('UseKsi','on')=='on'
            assert [float(mask[k]) for k in ('ksi','gamma','SecretionTC','DecompositionTC')]==[
                p[k] for k in ('InhibitionCoeff','SynapseResistance','SecretionTC','DissociationTC')]
            for prefix in ['A','E']:
                assert [float(body[prefix+k]) for k in ('Cm','Rm','RFm')]==[
                    p[k] for k in ('MembraneCapacity','MembraneResistance','FeedbackResistance')]
            out.append([name,gen,output,pulse['OOn'+output],pulse['OOff'+output],site,syn,sl,mask.get('UseKsi','inherit:19527'),
                        mem,ml,pos,ltline,n,lt['FB'],lt['IT'],lt['T']])
    write('MultiSizeCells','cell generator port start_s end_s input synapse synapse_line UseKsi segment segment_line distance zone_line L FB IT T',out)
    rows=[]
    for suffix in ['', '[2]']:
        cell='Simple Cells/Simple Cell MembraneCap'+suffix
        for sign in ['Synapse','Synapse1']:
            system=cell+'/'+sign
            incoming=[a for s,i,a,p,b,q in edges if s==system and b=='Fcn']
            assert incoming==([] if sign=='Synapse' else ['Inertial Link'])
            fcn,expr=next((i,d['Expr']) for i,s,k,t,r,d in blocks if s==system and t=='Fcn')
            gain=next(d['Gain'] for i,s,k,t,r,d in blocks if s==system and k=='Gain')
            body={k:d['ACm']for i,s,k,t,r,d in blocks if s==cell and 'ACm' in d}
            source,= [a for s,i,a,p,b,q in edges if s==cell and b==sign]
            rows.append([cell,source,sign,fcn,expr,','.join(incoming) or 'unconnected',gain,
                        body['Simple Membrane'],body['Simple Membrane1']])
    write('MembraneCap','cell input synapse Fcn_line expression Fcn_source gain dendrite_F soma_F',rows)
    model=next(base.rglob('MN_Renshow_system.mdl'))
    _,cells,lines=mdl(model)
    g=next(d for i,s,n,k,r,d in cells if not s and 'Generator' in n)
    result=[]
    raw=model.read_text(encoding='latin1').splitlines()
    for suffix in ['','1']:
        motor='Size3 Cell'+suffix; ret='Simple Cell'+suffix
        line=int(next(i for i,s,k,t,r,d in cells if not s and k==motor))
        mask=dict(re.findall(r'BlockName\s+"(Synapse\d+)"\s+DialogParameters\s*\{\s+ksi\s+"(.*?)"','\n'.join(raw[line:line+31])))
        assert mask.get('Synapse2')=='0.2' and mask.get('Synapse3','2')==('1' if suffix else '2')
        for s,i,a,p,b,q in lines:
            if s or b not in (motor,ret):continue
            if 'Generator' in a:assert p=='1'
            result.append([i,a.replace('\\n',' '),p,b,q,1/(float(g['ST'])*float(g['P'+p])) if 'Generator' in a else '',
                        mask.get('Synapse2') if q=='1' and b==motor else mask.get('Synapse3','2') if q=='5' else '2'])
    assert len(result)==6
    write('Renshaw','line source output target input Hz ksi',result)

if __name__=='__main__':extract(Path(sys.argv[1]))
