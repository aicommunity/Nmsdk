"""Trace both N05 paths and compare complete cycles against the CEUR raster."""
import re,sys
import numpy as np
from sources import mdl as parse
from n05_history import out,table,mdl,lib,hashlib,csv,Path

def rows(path):
    with path.open(encoding='utf-8-sig') as file:return list(csv.DictReader(file))

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def topology(path):
    _,_,edges=parse(path/mdl)
    gen='Two-output\\nPulse Generator'
    motor='Size3 Cell'
    renshaw='Simple Cell'
    wires={(a,sp,z,dp) for s,l,a,sp,z,dp in edges if z and 'Cell' in z}
    required={(gen,'1',motor+i,'1') for i in ('','1')}|{(motor+i,'1',renshaw+i,'1') for i in ('','1')}
    second=(renshaw+'1','1',motor+'1','5')
    first=(renshaw,'1',motor,'5')
    assert wires in (required|{second},required|{first,second}),wires
    raw=(path/mdl).read_bytes().decode('latin1')
    overrides=re.findall(r'BlockName\s+"Synapse([23])"\s+DialogParameters\s*\{\s+ksi\s+"(.*?)"',raw)
    assert len(overrides)==3
    k=overrides[0][1]
    assert overrides==[('2',k),('2',k),('3','1')]
    _,blocks,_=parse(path/lib)
    default,=[d['ksi'] for l,s,n,kind,r,d in blocks if s=='Sized Cells/Size3 Cell' and n=='Synapse3']
    return k,default if first in wires else '0'

def run(folders,partial=False):
    output=[];windows=[];signals=[];events=[];classes={}
    raster=rows(out.parent/'Cycle-Raster.csv')
    refs={tag:np.array([int(r['count']) for r in raster if r['source']=='Raster-Positions'
                         and r['figure']=='10' and r['signal']==tag]) for tag in ('motor','motor_open')}
    assert all(len(v)==13 for v in refs.values())
    for i,row in enumerate(rows(out/'Sources.csv'),1):
        pair=row['pair']
        found=[f/pair for f in folders if (f/pair/str(500+i)/'B_50_tol_0_2/settings.csv').is_file()]
        if not found and partial:continue
        parent,=found
        snap=parent/'NeuroMatlab'
        assert digest(snap/mdl)==row['sha256'] and digest(snap/lib)==row['library_sha256']
        k,ret=topology(snap)
        d=parent/str(500+i)
        ports=rows(d/'ports.csv')
        for mode in ('A','B_50_tol'):
            a,b=[d/f'{mode}_0_{n}' for n in (1,2)]
            settings,=rows(a/'settings.csv')
            again,=rows(b/'settings.csv')
            assert settings['Repeat']=='1' and again['Repeat']=='2' and dict(again,Repeat='1')==settings
            assert rows(a/'treatment.csv')==rows(b/'treatment.csv')
            assert {f.name for f in a.glob('b*p*.csv')}=={f.name for f in b.glob('b*p*.csv')}=={r['key']+'.csv' for r in ports}
            assert settings['Solver']=='ode45'
            assert rows(a/'masks.csv')==rows(b/'masks.csv')
            pars={r['Mask']:float(r['Value']) for r in rows(a/'masks.csv') if 'Pulse Generator' in r['Block']}
            if mode!='A':assert pars['P1']==20 and float(settings['RelTol'])==1e-9
            edges={}
            for p in ports:
                file=p['key']+'.csv'
                sha=digest(a/file)
                assert sha==digest(b/file)
                signals.append([pair,mode,p['block'],p['port'],file,sha])
                label=p['block'].split('/')[-1]
                if p['port']!='1' or label.startswith('Mux'):continue
                t,y=np.loadtxt(a/file,delimiter=',').T
                assert t[-1]==1 and np.all(np.diff(t)>=0)
                fronts=t[1:][np.diff((y>.5).astype(int))>0]
                edges[label]=fronts
                events.extend([pair,mode,label,j,x] for j,x in enumerate(fronts,1))
            starts=edges['Two-output Pulse Generator']
            assert abs(starts[0]-.15)<1e-9 and np.allclose(np.diff(starts),pars['P1']*.001,atol=1e-9,rtol=0)
            for suffix,gain in [('',ret),('1','1')]:
                motor=edges['Size3 Cell'+suffix]
                ren=edges['Simple Cell'+suffix]
                signature=tuple(tuple(x) for x in (starts,motor,ren))
                group=classes.setdefault(signature,len(classes)+1)
                expected=refs['motor_open' if gain=='0' else 'motor']
                counts=np.diff(np.searchsorted(motor,starts))
                scores=[]
                for j in range(len(counts)-12):
                    sample=counts[j:j+13]
                    score=int(sum(sample!=expected))
                    scores.append(score)
                    windows.append([pair,mode,'Size3 Cell'+suffix,j+1,starts[j],score,' '.join(map(str,sample))])
                output.append([pair,mode,'Size3 Cell'+suffix,k,gain,settings['RelTol'],pars['P1'],
                               len(starts),len(motor),len(ren),group,len(scores),min(scores,default=None),scores.count(0)])
    print(len(output),'paths',len(classes),'distinct event sets',len(signals),'signal pairs',len(windows),'windows')
    if not partial:
        assert len(output)==132
        table('Profiles.csv','pair mode motor input_ksi feedback_ksi rel_tol period_ms generator_edges motor_edges renshaw_edges event_set windows min_mismatch exact',output)
        table('Windows.csv','pair mode motor first_cycle start_s mismatch counts',windows)
        table('Signals.csv','pair mode path port file sha256_both',signals)
        table('Events.csv','pair mode block event time_s',events)
    return output

if __name__=='__main__':run(list(map(Path,sys.argv[1:])))
