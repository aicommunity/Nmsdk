"""N03. Control the two possible tenfold ratios in the 2012 manuscript."""
from inertia import protocol as previous, run, table, Path, read, root, np, sys, json, setp, csv, checksum
import inertia,midpoint
from recurrent_results import read_rows, measured, events
from matlab_results import Run,digest,interval
from copy import deepcopy
from functools import lru_cache

protocol=root/'Experiments/N03-Ratio.json'
label='Results/N03-Source'
out=root/label
ids=['Mixed','Slow']
modes={'C_native':(1,100),'C_slow10':(1,10),'C_fast10':(10,100)}
treatments=['C_native','C_slow10','C_fast10']
cells={1:'Mixed',10:'Ten',100:'Slow'}
cols={'Mixed':'7','Slow':'8'}

def design():
    spec=json.loads(previous.read_text(encoding='utf-8'))
    b,=[x for x in spec['batches'] if x['group']=='N03T300']
    c=deepcopy(b['cases'][0])
    c.update(id='Ten',cell='Either of the two N03 dendrites changed to 10 nF')
    c['properties']['DendriteCapacity']=1.e-8
    b.update(group='N03Ratio',mode='C',hz=[8000,32000],cases=[c],ratio_modes_nF=modes,
             reference_series='Inertia.json N03T300, Mixed 1 nF and Slow 100 nF',
             stimulus_source='NPulseGeneratorGrid for both trigger and train')
    spec.update(publication='XX seminar Krasnoyarsk 2012, author manuscript, figure 4',
                origin='NeuroMatlab 38938b6. PulseNeuronMembraneCapacityTest. RC of the dendritic section, both ion channels changed together. Author text specifies a ratio of 10. C_native=1/100, C_slow10=1/10, C_fast10=10/100 nF. Soma unchanged.',
                batches=[b])
    protocol.write_bytes((json.dumps(spec,indent=2,ensure_ascii=False)+'\n').encode())

def prepare(folder,b,hz):
    inertia.prepare(folder,b,hz)
    m=read(folder/'Model_00.xml')
    comp=m.find('Model/Components')
    start=comp.find('StartPattern')
    gen=comp.find('PGenerator')
    for item in [start,gen]:item.set('Class','NPulseGeneratorGrid')
    setp(start,Delay=b['cases'][0]['stimulus']['start'])
    setp(gen,PatternDuration=b['active_s'])
    for part in ['Soma1','Dendrite1_1']:
        for channel in ['ExcChannel','InhChannel']:
            node=comp.find(f'NTen/Components/{part}/Components/{channel}/Parameters')
            assert float(node.findtext('Capacity'))==(1.e-7 if part=='Soma1' else 1.e-8)
            assert float(node.findtext('Resistance'))==1.e7
    midpoint.store_pair(m,folder)

def traces(raw,b,hz):
    for uid,q in inertia.traces(raw,b,hz):
        with np.load(inertia.out/f'N03T300-Mixed-{hz}.npz') as prev:assert np.array_equal(q['input'],prev['input'])
        yield uid,q

@lru_cache(maxsize=8)
def matlab(mode,uid):
    port='b0000'+cols[uid]+'p00'
    def read_port(n):
        file=root/'MATLAB/Direct/Signals'/('015-'+mode+'-0')/(port+str(n)+'.csv.gz')
        return np.loadtxt(file,delimiter=',').T
    t,x=read_port(3)
    return events(*read_port(1)),t,x

def cpp(cap,hz):
    folder,group=(out,'N03Ratio') if cap==10 else (inertia.out,'N03T300')
    case=cells[cap]
    expected=[r['numeric_sha256'] for r in read_rows(folder/'Repeat.csv')
              if r['group']==group and r['cell']==case and r['Hz']==str(hz)]
    with np.load(folder/f'{group}-{case}-{hz}.npz') as q:
        assert expected==[checksum(q)]*2
        t=q['end_s']
        fronts,ends=measured(t-1/hz,q['input'])
        assert len(fronts)==7 and np.allclose(fronts,5.+.3*np.arange(7),rtol=0,atol=1.e-10)
        assert np.allclose(ends-fronts,.001,rtol=0,atol=1.e-10)
        for tag,flag,offset,potential in [('PulseLib',q['on_s']>=0,q['on_s'],q['dendrite_au']),
                         ('NArticleNeuron',q['ref_event']>0,q['ref_offset_s'],q['ref_dendrite_au'])]:
            yield tag,(t[flag]-1/hz+offset[flag],t,potential)

def register(folder):
    pairs=[];settings=[]
    for mode,caps in modes.items():
        for suffix in ['', '_tol']:
            key=mode+suffix
            series=Run(folder/'015',key,0)
            rows=series.verify()
            assert len(rows)==10 and all(r[-1] for r in rows)
            pairs.extend(rows)
            for cell in ['Simple Cell MembraneCap','Simple Cell MembraneCap[2]']:
                for port in (1,3):series.read(cell,port)
            t,x=series.read('Two-output Pulse Generator')
            onset,end=measured(t,x)
            assert np.allclose(onset,5.+.3*np.arange(7),rtol=0,atol=1.e-10)
            assert np.allclose(end-onset,.001,rtol=0,atol=1.e-10)
            for i,d in enumerate(series.folders,1):
                saved,=read_rows(d/'settings.csv')
                assert saved['Solver']=='ode45' and float(saved['RelTol'])==(1.e-7 if suffix else .001)
                meta=json.loads(saved['Metadata'])
                assert meta['MaxStepSize']==.001
                masks=read_rows(d/'masks.csv')
                for u,cap in zip(ids,caps):
                    part='Simple Cell MembraneCap'+('[2]' if u=='Slow' else '')
                    for membrane,v in [('Simple Membrane',cap),('Simple Membrane1',100)]:
                        vals={m['Mask']:float(m['Value']) for m in masks
                              if m['Block'].endswith('/'+part+'/'+membrane) and m['Mask'] in ['ARm','ERm','ACm','ECm']}
                        assert vals['ARm']==vals['ERm']==1.e7
                        assert vals['ACm']==vals['ECm'] and abs(vals['ACm']*1.e9-v)<1.e-10
                settings.append([series.key,i,saved['Version'],saved['Solver'],meta['MaxStepSize'],saved['RelTol'],
                                 *caps,100,digest(d/'masks.csv'),len(onset)])
            if mode=='C_native':
                original=Run(folder.parent/('n03tol' if suffix else 'baseline1')/'015','A'+suffix,0)
                assert series.ports==original.ports
                for path in series.folders[0].glob('b*p*.csv'):
                    assert digest(path)==digest(original.folders[0]/path.name),path
    assert len(pairs)==60
    table('MATLAB/Direct/Ratio-Repeat','series signal bytes first_sha256 second_sha256 identical',pairs)
    table('MATLAB/Direct/Ratio-Solver','series repeat version solver max_step_s rel_tol dendrite1_nF dendrite2_nF soma_nF mask_sha256 inputs',settings)

def compare_ratio():
    results=[]
    for mode,caps in modes.items():
        for uid,cap in zip(ids,caps):
            for tol in ['','_tol']:
                reference,t0,z=matlab(mode+tol,uid)
                for hz in [8000,32000]:
                    for method,(events1,t,y) in cpp(cap,hz):
                        diff=y-np.interp(t,t0,z)
                        delta=(events1[0]-reference[0])*1000 if len(reference) and len(events1) else None
                        freq=100*(interval(events1)/interval(reference)-1) if min(len(reference),len(events1))>1 else None
                        peak=y.max()-z.max()
                        good=(len(reference)==len(events1) and abs(peak)<=.0005
                              and (not len(reference) or abs(delta)<=.25)
                              and (len(reference)<2 or abs(freq)<=1.))
                        results.append([mode+tol,uid,cap,hz,method,len(reference),len(events1),delta,freq,
                                        np.max(np.abs(events1-reference))*1000 if len(reference)==len(events1)>0 else None,
                                        z.max(),y.max(),peak,max(abs(diff)),np.sqrt(np.mean(diff*diff)),good])
    table(label+'/Comparison','mode signal dendrite_nF Hz method matlab_count count delta_first_ms frequency_error_pct max_event_delta_ms matlab_peak_au peak_au delta_peak_au max_delta_au rms_au pass_all',results)
    print(sum(r[-1] for r in results),'/',len(results),'comparisons pass')

def raster(control=False):
    points=read_rows(out/'Events.csv')
    pixels=read_rows(out/'Pixels.csv')
    origin,=read_rows(out/'Origin.csv')
    dx=1./float(origin['px_per_s'])
    rows=[];late=[];decay=[]
    for uid in ids:
        found=np.array([float(r['time_s']) for r in points if r['signal']==uid])
        times,y,dy=np.array([[float(r[k]) for k in ['time_s','potential_au','pixel_au']]
                            for r in pixels if r['signal']==uid]).T
        if uid=='Slow':
            for start,stop in [(7.,9.),(7.1,9.5),(7.2,9.2)]:
                q=(times>=start)&(times<stop)
                decay.append([start,stop,q.sum(),-1./np.polyfit(times[q],np.log(y[q]),1)[0]])
        def evaluate(group,cap,method,hz,trace):
            ev,t,x=trace
            # A dark pixel measures a position with finite width in both
            # coordinates. Compare its ordinate with the entire local band.
            low=np.interp(times-dx,t,x);high=np.interp(times+dx,t,x)
            limits=np.array([[np.min(x[i:j]),np.max(x[i:j])] for i,j in zip(
                np.searchsorted(t,times-dx),np.searchsorted(t,times+dx,side='right'))])
            band_low=np.minimum(np.minimum(low,high),limits[:,0])
            band_high=np.maximum(np.maximum(low,high),limits[:,1])
            err=np.maximum(0,np.maximum(band_low-y,y-band_high))/dy
            diff=(ev-found)*1000 if len(ev)==len(found) else np.array([])
            rows.append([uid,group,cap,method,hz,len(found),len(ev),found[-1],ev[-1] if len(ev) else None,
                         np.max(abs(diff)) if len(diff) else None,np.sqrt(np.mean(diff**2)) if len(diff) else None,
                         np.sum(abs(diff)<=1000*dx) if len(diff) else None,len(y),np.sum(err<=1.+1e-10),
                         np.max(err),np.max(x)])
            if len(diff):
                for i,s in enumerate(diff):late.append([uid,group,cap,method,hz,i+1,found[i],ev[i],s])
        for mode,caps in modes.items():
            cap=caps[ids.index(uid)]
            for suffix in ['', '_tol']:
                key=mode+suffix if control else 'A'+suffix
                evaluate(mode,cap,'ode45'+suffix,0,matlab(key,uid))
            for hz in [8000,32000]:
                for tag,trace in cpp(cap,hz):evaluate(mode,cap,tag,hz,trace)
            if not control:break
    table(label+'/Raster','signal treatment dendrite_nF method Hz raster_count count raster_last_s last_s max_ms rms_ms within_pixel pixels within_band max_excess_px peak_au',rows)
    table(label+'/Offsets','signal treatment dendrite_nF method Hz event raster_s simulated_s difference_ms',late)
    table(label+'/Recovery','start_s stop_s points fitted_tau_s',decay)

if __name__=='__main__':
    task=sys.argv[1]
    if task=='design':design()
    elif task=='raster':raster()
    elif task=='report':
        register(Path(sys.argv[2]))
        raster(True)
        compare_ratio()
    else:run(Path(task).resolve(),protocol,out,prepare,traces)
