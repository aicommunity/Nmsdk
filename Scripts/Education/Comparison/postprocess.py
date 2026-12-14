"""Derived diagnostics for the final C++ matrix, never inferring a MATLAB trace."""
from campaign import *
from collections import Counter
import gzip, shutil

def rows(path):
    return list(csv.DictReader((root/path).open(encoding='utf-8-sig')))

def events(mask):
    return np.flatnonzero(mask & ~np.r_[False,mask[:-1]])

def write_detail(base):
    d=base/'Elements/8000-1'
    target=root/'Results/Internal'
    target.mkdir(exist_ok=True,parents=True)
    stats=[]
    for f in (d/'StatisticLog').glob('*.txt'):
        x=np.loadtxt(f,ndmin=2)
        y=np.loadtxt(base/'Elements/8000-2/StatisticLog'/f.name,ndmin=2)
        assert np.array_equal(x,y)
        with (target/(f.name+'.gz')).open('wb') as stream:
            stream.write(gzip.compress(f.read_bytes(),mtime=0))
        stats.append([f.stem,x.shape[0],x.shape[1]-2,hashlib.sha256(x.tobytes()).hexdigest()])
    for name,n,dend in [('Single',1,0),('Ten',1,3),('Lag',2,2),('Relay',1,0)]:
        a=load(d,name+'.Channels')[:,2:]
        g=load(d,name+'.Conductance')[:,2:]
        voltage=a[:,dend:n+dend]+a[:,2*dend+n:]
        signal=load(d,name+'.Signal')[:,2]
        t=load(d,name+'.Output')[:,1]
        soma=load(d,name+'.Output')[:,2]
        assert np.max(abs(voltage.mean(1)-soma))<2e-14
        current=-a*g # shunt current from the g*u term in the ionic balance
        np.savetxt(target/(name+'-derived.csv.gz'),np.column_stack([t,voltage.sum(1),voltage.mean(1),2*signal,current]),delimiter=',',
                   header='start_s,sum_au,mean_au,feedback_au,'+','.join('shunt_Gu_'+str(j) for j in range(current.shape[1])),comments='')
    table('Results/Internal/Repeat','signal samples columns sha256',stats)

def metrics():
    ms=rows('Results/Measurements.csv')
    ds=rows('Results/Comparison.csv')
    flags=defaultdict(list)
    for x in ms:flags[tuple(x[k] for k in ('group','case','hz','implementation'))].append(x['sha256'])
    assert all(len(v)==2 and len(set(v))==1 for v in flags.values())
    diagnostics=[]; width=[];det=[];steps=[];cause=[];count=Counter(); trials=defaultdict(list)
    for row in ds:
        tag,key,hz=row['group'],row['case'],int(row['hz'])
        fname=root/f'Results/Traces/{tag}-{key}-{hz}.csv.gz'
        tr=np.loadtxt(fname,delimiter=',',skiprows=1)
        ix=events(tr[:,2]>0)
        t=tr[:,1]
        transitions=events(tr[:,4]>0)
        off=events(tr[:,4]<=0)
        spikes=[]
        for start in transitions:
            trailing=off[off>start]
            if len(trailing):spikes.append((trailing[0]-start)*1000/hz)
            else:spikes.append('open')
        width.append([tag,key,hz,len(ix),';'.join(map(str,ix)),';'.join(map(str,tr[ix,0])),
                      ';'.join(map(str,spikes)),';'.join(map(str,np.diff(t[transitions]))),
                      ';'.join(map(str,np.diff(t[tr[:,6]>0]-1000/hz+1000*tr[tr[:,6]>0,7])))])
        gap=abs(tr[:,3]-tr[:,5])
        def first(threshold):
            idx=np.flatnonzero((t>0)&(gap>threshold))
            return t[idx[0]] if len(idx) else None
        diagnostics.append([tag,key,hz,tr[0,3],tr[0,5],tr[ix[0]-1,3],tr[ix[0]-1,5],first(1.e-11),first(.0005),np.max(gap)])
        if tag.startswith('Fig') or tag.startswith('Grid_Fig'):
            var='C5' if tag.startswith('Grid_') else 'C4'
            fig=tag.removeprefix('Grid_')[:4]
            count[(var,hz)]+=1
            if row['match']=='True':count[(var,hz,'pass')]+=1
            rt=float(row['reference']); delta=rt-float(row['paper_estimate'])
            det.append([var,tag,key,hz,'ms' if fig=='Fig8' else 'model_unit',row['paper_estimate'],row['native'],rt,delta,float(row['native'])-float(row['paper_estimate']) if row['native'] else None])
            trials[(var,hz)].append(row)
    for (var,hz),part in trials.items():
        def biggest(name):return max([float(q[name]) for q in part if q[name]] or [0.])
        steps.append([var,hz,1e3/hz,1e-3*(1000000//hz),len(part),count[(var,hz,'pass')],biggest('peak_difference_au'),biggest('delay_difference_ms'),biggest('max_abs_au')])
    table('Results/Paper-Check','series group case Hz unit paper native reference ref_minus_paper native_minus_paper',det)
    table('Results/Event-Intervals','group case Hz inputs input_tick input_clock_s native_level_duration_ms native_ISI_ms reference_ISI_ms',width)
    table('Results/First-Divergence','group case Hz initial_native_au initial_ref_au prior_native_au prior_ref_au first_above_1e-11au_ms first_above_0.0005au_ms max_including_initial_au',diagnostics)
    table('Convergence/Steps','series Hz integration_ms clock_ms cases match peak_gap_au delay_gap_ms max_gap_including_events_au',steps)
    print('measured',len(ms),'paired',len(ds),'steps',steps,flush=True)
    original=rows('Results/Before-Init.csv')
    before={(x['group'],x['case'],x['hz']):x for x in original if x['trial']=='1' and x['implementation']=='PulseLib'}
    changed=[]
    for x in ms:
        k=x['group'],x['case'],x['hz']
        if x['implementation']!='PulseLib' or x['trial']!='1' or k not in before:continue
        old=before[k]
        changed.append([*k,old['peak_au'],x['peak_au'],old['count'],x['count'],old['sha256']==x['sha256']])
    table('Results/Corrections','group case Hz old_peak_au new_peak_au old_count new_count unchanged',changed)
    for row in rows('Reference-Neuron/Python-Check.csv'):
        assert float(row['abs_difference'])<(.01 if row['group'].startswith('Fig8') else .00001)
    print('python',len(rows('Reference-Neuron/Python-Check.csv')))

def figures():
    directory=root/'Figures'
    directory.mkdir(exist_ok=True,parents=True)
    def plot(key,title,xlab,ylab,lines):
        xmin=min(min(x) for _,x,y in lines);xmax=max(max(x) for _,x,y in lines)
        ymin=min(min(y) for _,x,y in lines);ymax=max(max(y) for _,x,y in lines)
        pad=max(.00001,(ymax-ymin)*.06);ymin-=pad;ymax+=pad
        sx=lambda x:88+814*(x-xmin)/(xmax-xmin)
        sy=lambda y:407-292*(y-ymin)/(ymax-ymin)
        svg=['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="490" viewBox="0 0 960 490"><rect width="100%" height="100%" fill="white"/><g font-family="Segoe UI, sans-serif" fill="#162943">']
        def label(x,y,s,size=15,align='start'):svg.append(f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{size}">{s}</text>')
        label(34,36,title,23)
        label(88,100,ylab,14);label(900,470,xlab,16,'end')
        for v in np.linspace(ymin,ymax,6):
            y=sy(v);svg.append(f'<path d="M88,{y}H902" stroke="#d7e2ea"/>');label(75,y+5,f'{v:.4f}',14,'end')
        for v in np.linspace(xmin,xmax,7):label(sx(v),433,f'{v:g}',14,'middle')
        for i,(name,x,y) in enumerate(lines):
            c=['#116459','#c45723','#324ebb','#7e3686'][i]
            svg.append(f'<rect x="{88+215*i}" y="57" width="16" height="5" fill="{c}"/>')
            label(110+215*i,65,name,15)
            pts=' '.join(f'{sx(a):.2f},{sy(b):.2f}' for a,b in zip(x,y))
            svg.append(f'<polyline points="{pts}" stroke="{c}" fill="none" stroke-width="2.3" stroke-linejoin="round"/>')
            if len(x)<20:
                for a,b in zip(x,y):svg.append(f'<circle cx="{sx(a)}" cy="{sy(b)}" r="3.8" fill="{c}"/>')
        (directory/(key+'.svg')).write_text(''.join(svg)+'</g></svg>',encoding='utf8')
    data=rows('Results/Comparison.csv')
    def panel(key,items,title,xlab,ylab):
        panel=[(name,range(1,len(items)+1),[float(x[q]) for x in items]) for name,q in [('PulseLib','native'),('NArticleNeuron','reference'),('Статья, оценка','paper_estimate')]]
        plot(key,title,xlab,ylab,panel)
    chosen=[r for r in data if r['hz']=='8000']
    k=sorted([r for r in chosen if r['group'].startswith('Fig7')],key=lambda r:int(r['case'][3:]))
    if len(k)==10:panel('Synapses',k,'Пиковый потенциал при синхронном возбуждении, 0,125 мс','Число синапсов','усл. ед.')
    for num,name in [(6,'Пиковый потенциал'),(8,'Задержка первого разряда')]:
        lines=[]
        for tag,col in [('PulseLib','native'),('Эталон','reference')]:
            for n in (1,2):
                k=[r for r in chosen if r['group']==f'Fig{num}_S{n}']
                if len(k)==4 and all(r[col] for r in k):lines.append((f'{tag}, Ns={n}',range(4),[float(r[col]) for r in k]))
        if lines:plot(f'Fig{num}',name+' при увеличении длины дендрита','Число участков дендрита','усл. ед.' if num==6 else 'мс',lines)
    for n in ['IaF','CSNM']:
        tr=np.loadtxt(root/f'Results/Traces/Fig5-{n}-8000.csv.gz',delimiter=',',skiprows=1)
        cut=(tr[:,1]>-3)&(tr[:,1]<55)
        plot(n,'Ответ на первый импульс, '+n,'Время от фронта, мс','усл. ед.',[(tag,tr[cut,1],tr[cut,i]) for tag,i in [('PulseLib',3),('NArticleNeuron',5)]])
    stats=rows('Results/Stationary.csv')
    plot('Resistance','Вклад одновременно активных синапсов при насыщении','Число синапсов','Доля изменения',[(f'Rs / Rm = {r}',range(1,21),[float(v['measured_change']) for v in stats if v['panel']=='b' and v['Rs_over_Rm']==r]) for r in ['1','10']])
if __name__=='__main__':
    write_detail(Path(sys.argv[1]));metrics();figures()
