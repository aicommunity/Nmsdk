"""Matched one-factor timing comparisons, indexed by the first differing spike."""
from comparison_index import root,read
import csv,hashlib,json,sys
from pathlib import Path
from collections import Counter
import numpy as np

out=root/'Model-History/Timing'
groups={'NeuronSizeActivity':('003','A',1,.04,.4,2),'PresynapticInhibition':('004','A',1,.04,.05,10),
        'FF10':('007','A',2,0.,.1,10),'FF50':('007','A',1,0.,.02,50),'Pairs':('012','A',1,.15,1.,1),
        'N03T150':('015','B_T150',1,5.,.15,14),'N03T300':('015','A',1,5.,.3,7),'N03T600':('015','B_T600',1,5.,.6,4)}
base7={'003':'n01tol','004':'n01tol','007':'n02tol','012':'n02special','015':'n03tol'}

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def save(file,header,values):
    out.mkdir(exist_ok=True,parents=True)
    with (out/(file+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows([header.split(),*values])

def original():
    cpp={}
    mat={}
    labels={}
    sources={}
    data=read('Model-History/Matched-Cases.csv')
    bad=[(i,r) for i,r in enumerate(data,2) if r['both']=='True' and r['all_three_025ms']=='False']
    assert len(bad)==58
    wanted={(r['group'],r['case']) for _,r in bad}
    assert len(wanted)==17
    for r in data:
        g,c=r['group'],r['case']
        if (g,c) not in wanted or r['criterion']=='standard_and_all_events':continue
        model,mode,*_=groups[g]
        labels[g,c]=r['matlab_cell']
        table=r['table']
        if table not in sources:sources[table]=read(table)
        exp=7 if '_tol-' in r['series'] else 3
        assert r['series']==model+'-'+mode+('_tol' if exp==7 else '')+'-0'
        pair=[]
        for k in ('native_row','reference_row'):
            row=sources[table][int(r[k])-2]
            m=np.fromstring(row['matlab_events_ms'],sep=';')
            v=np.fromstring(row['cpp_events_ms'],sep=';')
            assert len(m)==int(row['matlab_count']) and len(v)==int(row['cpp_count'])
            np.testing.assert_array_equal(mat.setdefault((g,c,exp),m),m)
            pair.append(v)
        key=(g,c,int(r['Hz']))
        for prev,v in zip(cpp.setdefault(key,pair),pair):np.testing.assert_allclose(prev,v,atol=1e-6,rtol=0)
    return cpp,mat,labels,bad

def delta(a,b):
    if len(a)!=len(b) or len(a)==0:return None
    return float(np.max(abs(a-b)))
def assess(m,n,a):
    errors=[delta(m,n),delta(m,a),delta(n,a)]
    return [len(m),len(n),len(a),*errors,all(x is not None and x<=.25 for x in errors)]

def first(m,n,a):
    assert len(m)==len(n)==len(a)>0
    matrix=np.vstack([m,n,a])
    spread=np.ptp(matrix,axis=0)
    k=int(np.flatnonzero(spread>.25)[0])
    peak=int(np.argmax(spread))
    pairs=['MATLAB-PulseLib','MATLAB-Article','PulseLib-Article']
    diff=np.vstack([abs(m-n),abs(m-a),abs(n-a)])
    return [k+1,*matrix[:,k],spread[k],' '.join(pairs[i] for i in np.flatnonzero(diff[:,k]>.25)),
            peak+1,spread[peak],spread[-1]]

def matlab(folders,mat,labels):
    saved={}
    ledger=[]
    records=[]
    for exp in [7,9,11]:
        for (group,case),block in sorted(labels.items()):
            mid,mode,port,start,period,count=groups[group]
            base=Path('.lab/mw')/base7[mid] if exp==7 else folders[mid=='015']/f'tol{exp}'
            model=base/mid
            folder=mode+'_tol_0_'
            pair=[model/(folder+str(i)) for i in [1,2]]
            key=mid,mode,exp
            if key not in saved:
                modelpath,checksum=(model/'source.txt').read_text(encoding='utf-8-sig').splitlines()[:2]
                assert sha(base/'NeuroMatlab'/modelpath)==checksum
                assert sha(Path('.lab/NeuroMatlab')/modelpath)==checksum
                assert sha(base/'NeuroMatlab/NeuroModelerLibrary.mdl')==sha(Path('.lab/NeuroMatlab/NeuroModelerLibrary.mdl'))
                prior=Path('.lab/mw')/base7[mid]/mid/(folder+'1')
                ports=rows(model/'ports.csv')
                for i,d in enumerate(pair,1):
                    settings,=rows(d/'settings.csv')
                    assert settings['Solver']=='ode45' and float(settings['RelTol'])==10.**(-exp)
                    assert int(settings['Repeat'])==i and json.loads(settings['Metadata'])['MaxStepSize']==.001
                    assert sha(prior/'masks.csv')==sha(d/'masks.csv')
                    records.append([*key,i,settings['Version'],checksum,sha(d/'masks.csv'),sha(d/'run.mat')])
                for entry in ports:
                    f=entry['key']+'.csv'
                    h=sha(pair[0]/f)
                    assert h==sha(pair[1]/f)
                    ledger.append([*key,f,h])
                saved[key]=ports
            def output(name,num):
                entry,=[r for r in saved[key] if r['block']==name and int(r['port'])==num]
                return np.loadtxt(pair[0]/(entry['key']+'.csv'),delimiter=',').T
            maximum=100 if mid in ('003','004') else 1
            def edges(t,y):
                return t[(y>maximum/2)&np.r_[True,y[:-1]<=maximum/2]]
            t,y=output(block.split('/')[0]+'/Two-output Pulse Generator',port)
            assert set(np.unique(y))=={0.,float(maximum)}
            begin=edges(t,y)
            finish=t[1:][np.diff(y)<0]
            np.testing.assert_allclose(begin,start+period*np.arange(count),atol=1e-10,rtol=0)
            np.testing.assert_allclose(finish,begin+.001,atol=1e-10,rtol=0)
            ev=edges(*output(block,2 if mid in ('003','004') else 1))
            train=1000*(ev[(ev>=begin[0])&(ev<t[-1])]-begin[0])
            if exp==7:np.testing.assert_allclose(train,mat[group,case,exp],atol=1e-6,rtol=0)
            mat[group,case,exp]=train
    save('MATLAB','id mode reltol_exponent repeat version source_sha256 masks_sha256 run_sha256',records)
    save('Signals','id mode reltol_exponent file both_sha256',ledger)

def ff50(cpp,folder):
    reference={}
    d=folder/'tol11/007'
    for port in rows(d/'ports.csv'):
        if port['port']!='1':continue
        if port['block'].split('/',1)[1] not in ('Small','Large 2','Small1','Large 2-1'):continue
        t,y=np.loadtxt(d/'A_tol_0_1'/(port['key']+'.csv'),delimiter=',').T
        reference[port['block'].split('/',1)[1]]=1000*t[(y>.5)&np.r_[True,y[:-1]<=.5]&(t<1.)]
    previous={r['cell']:r['numeric_sha256'] for r in read('Results/Inertia/Repeat.csv') if r['group']=='FF50' and r['Hz']=='32000'}
    checks=rows(out/'Repeat.csv')
    runs=[]
    samples=[]
    profile=json.loads((out/'Grid.json').read_text())['batches'][0]
    for hz in profile['hz']:
        for c in profile['cases']:
            uid=c['id']
            with np.load(out/f'FF50-{uid}-{hz}.npz') as data:
                key=hashlib.sha256()
                for name in sorted(data):
                    key.update(name.encode())
                    key.update(data[name].tobytes())
                assert [r['numeric_sha256'] for r in checks if int(r['Hz'])==hz and r['cell']==uid]==[key.hexdigest()]*2
                t=data['end_s']
                assert np.array_equal(data['input'],np.arange(hz)%(hz//50)<hz//1000)
                trains=[]
                for impl,mask,offset in [('PulseLib',data['on_s']>=0,data['on_s']),
                                         ('NArticleNeuron',data['ref_event']>0,data['ref_offset_s'])]:
                    stamps=(t[mask]-1/hz+offset[mask])*1000
                    trains.append(stamps)
                    for i,x in enumerate(stamps,1):samples.append([uid,hz,impl,i,x])
                if uid=='L2P4':
                    if hz==32000:
                        for prev,y in zip(cpp['FF50',uid,hz],trains):
                            np.testing.assert_allclose(prev,y,atol=1e-6,rtol=0)
                    cpp['FF50',uid,hz]=trains
                if hz==32000:assert previous[uid]==key.hexdigest()
                runs.append([uid,hz,*assess(reference[c['cell']],*trains)])
    save('FF50','case Hz matlab_count native_count reference_count matlab_native_ms matlab_reference_ms native_reference_ms all_three',runs)
    save('FF50-Events','case Hz model index time_ms',samples)

def report(cpp,mat,labels,bad):
    controls=[]
    grid=[]
    trains=[]
    for g,c in sorted(labels):
        for exp in [3,7,9,11]:
            m=mat[g,c,exp]
            for i,v in enumerate(m,1):trains.append([g,c,exp,i,v])
        for low,high in [(3,7),(7,9),(9,11)]:
            x,y=mat[g,c,low],mat[g,c,high]
            controls.append([g,c,low,high,len(x),len(y),delta(x,y)])
        for hz in sorted(h for a,b,h in cpp if (a,b)==(g,c)):
            for exp in [3,7,9,11]:
                grid.append([g,c,hz,exp,*assess(mat[g,c,exp],*cpp[g,c,hz])])
    save('Solver','group case exponent1 exponent2 count1 count2 max_ms',controls)
    save('Events','group case reltol_exponent index time_ms',trains)
    save('Grid','group case Hz reltol_exponent matlab_count native_count reference_count matlab_native_ms matlab_reference_ms native_reference_ms all_three',grid)
    findings=[]
    for line,r in bad:
        g,c,hz=r['group'],r['case'],int(r['Hz'])
        exp=7 if '_tol-' in r['series'] else 3
        m=mat[g,c,exp]
        n,a=cpp[g,c,hz]
        measures=assess(m,n,a)
        assert not measures[-1]
        np.testing.assert_allclose(measures[3:6],[float(r[k]) for k in ('matlab_native_ms','matlab_reference_ms','native_reference_ms')],atol=1e-6,rtol=0)
        high=max(h for u,v,h in cpp if (u,v)==(g,c))
        refined=mat[g,c,11]
        only_mat=assess(refined,n,a)[-1]
        only_cpp=assess(m,*cpp[g,c,high])[-1]
        joint=assess(refined,*cpp[g,c,high])[-1]
        cause=('unresolved' if not joint else 'either' if only_cpp and only_mat else
               'solver' if only_mat else 'grid' if only_cpp else 'joint')
        candidates=[row[2] for row in grid if row[:2]==[g,c] and row[3]==11 and row[-1]]
        findings.append([line,g,c,hz,exp,len(m),*first(m,n,a),high,only_mat,only_cpp,joint,cause,min(candidates,default='')])
    save('First-Difference','matched_row group case Hz reltol_exponent count first_index matlab_ms native_ms reference_ms first_spread_ms outside peak_index peak_spread_ms last_spread_ms finest_Hz solver_only finest_only joint control minimum_passing_Hz_at_11',findings)
    assert len(grid)==244 and len(findings)==58 and all(r[-3] for r in findings)
    assert Counter(r[-2] for r in findings)==dict(grid=37,solver=14,joint=6,either=1)
    summary=[]
    for g,c in sorted(labels):
        tests=[r for r in grid if r[:2]==[g,c] and r[3]==11]
        passed=[r[2] for r in tests if r[-1]]
        top=tests[-1]
        control=assess(mat[g,c,9],*cpp[g,c,top[2]])
        assert top[-1] and control[-1]
        failed=[r for r in findings if r[1:3]==[g,c]]
        summary.append([g,c,len(failed),min(r[6] for r in failed),top[4],
                        ' '.join(str(r[2]) for r in tests),' '.join(map(str,passed)),
                        top[2],*top[7:10],max(top[7:10]),max(control[3:6])])
    assert len(summary)==17 and sum(r[2] for r in summary)==58
    save('Recommended','group case flagged earliest_index count tested_Hz passing_Hz_at_11 finest_Hz matlab_native_ms matlab_reference_ms native_reference_ms worst_ms_at_11 worst_ms_at_9',summary)
    print(Counter(r[-2] for r in findings))
    print('max 9 to 11',max(r[-1] for r in controls if r[3]==11 and r[-1] is not None))
    for row in grid:
        if row[3]==11 and row[0]=='FF50':print(*row)

if __name__=='__main__':
    cpp,mat,labels,bad=original()
    matlab(list(map(Path,sys.argv[1:3])),mat,labels)
    ff50(cpp,Path(sys.argv[1]))
    report(cpp,mat,labels,bad)
