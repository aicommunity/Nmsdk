"""Topology from the SLX, then compare actual CSV exports only if supplied."""
from campaign import *
def subset(name):
    return [r for r in csv.DictReader((root/'MATLAB'/(name+'.csv')).open(encoding='utf-8-sig')) if '21Msk' in r['model']]
b={r['sid_or_line']:r for r in subset('Blocks')}
links=subset('Links')
values={(r['sid_or_line'],r['property']):r['expression'] for r in subset('Masks')}
def structure():
    rows=[]
    for k,item in b.items():
        name=item['name']
        if item['system']!='system_root' or item['kind']!='SubSystem' or not name.startswith('CSNM'):continue
        system='system_'+k
        parts=[j for j,v in b.items() if v['system']==system and v['source'].endswith('CSNM Compartment')]
        zone,=[j for j,v in b.items() if v['system']==system and v['source'].endswith('CSNM LTZone')]
        drives=[x for x in links if x['system']=='system_root' and x['target']==k and b.get(x['source'],{}).get('source','').endswith('Pulse Generator')]
        soma={x['target'] for x in links if x['system']==system and x['source']==zone and x['target'] in parts}
        ns=len(soma);nd=len(parts)-ns
        stim=drives[0]['source'] if drives else None
        threshold=float(values[zone,'T'])
        count=len(drives)
        tag='Syn'+str(count) if '-S' in name else f'S{ns}D{nd}'
        group=('Fig7_K'+('1' if count<=5 else '6')) if '-S' in name else ('Fig6_S' if threshold>0 else 'Fig8_S')+str(ns)
        rows.append([k,name,zone,len(parts),ns,nd,count,values[zone,'NM'],threshold,stim,values.get((stim,'OOn1')),values.get((stim,'OOff1')),group,tag])
    table('MATLAB/SLX-Structure','sid subsystem zone_sid compartments soma_feedback dendrite_parts driven_ports divisor threshold stimulus_sid on_s off_s candidate_group candidate_case',rows)
    return rows

def first_figure():
    # The root scopes in the pinned model observe these ports directly.
    rows=[]
    for sid,port,arm,case in [('16',1,'CSNM LTZone','IaF'),('9',2,'CSNM LTZone','CSNM'),
                              ('38',1,'LTZoneV2','IaF'),('58',2,'LTZoneV2','CSNM')]:
        block=b[sid]
        assert block['system']=='system_root'
        assert any(l['system']=='system_root' and l['source']==sid and l['port']==f'out:{port}'
                   and b[l['target']]['kind']=='Mux' for l in links)
        rows.append((sid,block['name'],port,arm,case,'23',b['23']['name'],1))
    table('MATLAB/SLX-Fig5','sid root_block output_port arm case stimulus_sid stimulus_block stimulus_port',rows)
    return rows

def compare(folder):
    # Keep MATLAB data separate from synthetic controls and fail on ambiguous port mapping.
    struct=structure()
    fig5=first_figure()
    results=[]
    for manifest in folder.glob('*/source.txt'):
        if '21Msk' not in manifest.read_text(encoding='utf-8-sig'):continue
        base=manifest.parent
        ports=list(csv.DictReader((base/'ports.csv').open(encoding='utf-8-sig')))
        def find(name,port):
            result=[p['key'] for p in ports if p['block'].split('/')[-1]==name and int(p['port'])==port and p['block'].count('/')==1]
            return result[0] if len(result)==1 else None
        for d in base.glob('*_*_*'):
            if not d.is_dir():continue
            mode,rate,rep=d.name.rsplit('_',2)
            hz=int(rate) or 8000
            mappings=[]
            for sid,name,zone,parts,ns,nd,n,div,t,stim,start,end,group,case in struct:
                if mode=='B_subthreshold':
                    if ns>2 or nd>3 or '-S' in name:continue
                    group=f'Fig6_S{ns}'
                mappings.append((sid,name,3,group,case,b[stim]['name'],1))
            if mode!='B_subthreshold':
                mappings.extend((sid,name,to,'Fig5',case,source,k) for sid,name,to,arm,case,_,source,k in fig5)
            for sid,name,to,group,case,source,k in mappings:
                trace=root/f'Results/Traces/{group}-{case}-{hz}.csv.gz'
                port=find(name,to);drive=find(source,k)
                if not trace.exists() or not port or not drive:continue
                data=np.loadtxt(d/(port+'.csv'),delimiter=',',ndmin=2)
                signal=np.loadtxt(d/(drive+'.csv'),delimiter=',',ndmin=2)
                if data.shape[1]!=2 or signal.shape[1]!=2:continue
                edges=np.flatnonzero(signal[:,1]>.5)
                if not len(edges):continue
                on=edges[0]
                front=signal[on,0]
                after=np.flatnonzero(signal[on+1:,1]<=.5)
                width_ms=(signal[on+1+after[0],0]-front)*1000 if len(after) else None
                x=np.loadtxt(trace,delimiter=',',skiprows=1)
                # Compare the first response only, measured from the recorded edge.
                dt=data[:,0]-front
                part=(x[:,1]>0)&(x[:,1]<=min(100,dt[-1]*1000))
                assert np.all(np.diff(dt)>=0) and dt[0]<=0 and part.any()
                v=np.interp(x[part,1]/1000,dt,data[:,1])
                for other,col in [('PulseLib',3),('NArticleNeuron',5)]:
                    diff=v-x[part,col]
                    results.append([mode,rate,rep,sid,name,group,case,other,front,width_ms,len(diff),np.max(abs(diff)),np.sqrt(np.mean(diff**2)),v.max()])
    assert results,'No unambiguous time series. Check exported ports.csv.'
    with (folder/'Simulink-Comparison.csv').open('x',encoding='utf-8-sig',newline='') as f:
        out=csv.writer(f);out.writerow('variant rate repeat SID name group case other edge_s input_width_ms n max_au rms_au peak_au'.split());out.writerows(results)
if __name__=='__main__':
    if len(sys.argv)>1:compare(Path(sys.argv[1]))
    else:structure();first_figure()
