"""Stationary ion channel comparison, Figure 5 of CEUR-WS 1452 paper 1."""
from pathlib import Path
import numpy as np
import csv,hashlib,json,sys,subprocess as sp

root=Path('Docs/Audit/Neuron-Models-Comparison')
dest=root/'Results/2015/Stationary'
cfg=json.loads((root/'Experiments/Figure5-2015.json').read_text())
cases=cfg['case']
def digest(f):
    with f.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def save(name,header,rows):
    dest.mkdir(exist_ok=True,parents=True)
    with (dest/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows([header.split(),*rows])
def read(f):
    with f.open(encoding='utf-8-sig') as s:return list(csv.DictReader(s))
def grid(x,factor=1):
    hz=cfg['cpp']['minimum_Hz']
    load=(1+x['N']/x['ratio'])**2/(cfg['membrane_ohm']*cfg['capacity_F'])
    while load/hz>cfg['cpp']['max_euler_factor']:hz*=2
    hz*=factor
    return hz,round(hz*cfg['duration_s'])
def cpp(base,exe,factor=1):
    base.mkdir(parents=True)
    with (base/'input.txt').open('w') as f:
        for i,x in enumerate(cases,1):
            print(i,x['ratio'],x['N'],cfg['membrane_ohm'],cfg['capacity_F'],cfg['channel_drive'],*grid(x,factor),file=f)
    for rep in [1,2]:
        sp.run([exe,'input.txt',f'applied{rep}.csv',f'trace{rep}.bin'],cwd=base,check=True)
    for ext in ['trace{}.bin','applied{}.csv']:
        assert digest(base/ext.format(1))==digest(base/ext.format(2))
    print('C++',len(cases),digest(base/'trace1.bin'))



def pixels():
    fig=cfg['figure']
    d=fig['pixel_radius']
    rows=[]
    def mark(panel,x,y,n,r):
        y0,y1=fig[panel]['y01']
        z=(y0-y)/(y0-y1)
        dz=d/(y0-y1)
        lo,mid,hi=[r(u)/(r(u)+n) for u in (x-d,x,x+d)]
        rows.append([panel,x,y,n,r(x),z,dz,lo,mid,hi,z+dz>=lo and z-dz<=hi,
                     z+dz>=1-hi and z-dz<=1-lo])
    x0,x1=fig['a']['log10_axis']
    for x,y in fig['a']['xy']:
        mark('a',x,y,1,lambda u:10**(-2+4*(u-x0)/(x1-x0)))
    for style,r in [('solid',1),('dashed',10)]:
        for n,(x,y) in enumerate(zip(fig['b']['x'],fig['b'][style],strict=True),1):
            mark('b',x,y,n,lambda u:r)
    save('Pixels','panel x_px y_px N ratio read uncertainty low predicted high remaining_ok change_ok',rows)
    for panel in 'ab':
        a=[row for row in rows if row[0]==panel]
        print(panel,len(a),sum(row[-2] for row in a),sum(row[-1] for row in a))

def compare(native,modern,legacy):
    rm,cm=cfg['membrane_ohm'],cfg['capacity_F']
    assert cfg['channel_drive']==-1 and cfg['feedback']==0
    hashes=[]
    def check(folder,filename):
        files=[folder/filename.format(i) for i in [1,2]]
        a,b=map(digest,files)
        assert a==b
        hashes.append([folder.name,filename.format(1),files[0].stat().st_size,a,b])
        return files[0]
    raw=np.memmap(check(native,'trace{}.bin'),dtype='<f8',mode='r').reshape(-1,5)
    applied=read(check(native,'applied{}.csv'))
    models=[]
    for folder,block in [(modern,'Neuron Elements/Ion System'),(legacy,'Old Neuron Elements/Neuro Channel')]:
        solver=(folder/'solver.txt').read_text().splitlines()
        assert solver[2:]==['NeuroModelerLibrary/'+block,'ode15s','1e-10','1e-12','0.001']
        series=np.loadtxt(check(folder,'trace{}.csv'),delimiter=',')
        t=series[:,0]
        assert series.shape[1]==1+len(cases) and np.isfinite(series).all()
        assert t[0]==0 and t[-1]==cfg['duration_s'] and np.all(np.diff(t)>0)
        links=read(folder/'applied.csv')
        assert len(links)==len(cases)
        models.append((series,links))
    old=iter(read(root/'Results/Stationary.csv'))
    rows=[]
    pos=0
    for i,(case,actual) in enumerate(zip(cases,applied,strict=True),1):
        r,n=case['ratio'],case['N']
        hz,count=grid(case)
        b=1+n/r
        g=n/(rm*r)
        target=1/b
        meta=[i,case['panel'],r,n,target]
        if case['previous']:
            prior=next(old)
            assert prior['panel']==case['panel'] and n==int(prior['N'])
            np.testing.assert_allclose([float(prior[k]) for k in ('Rs_over_Rm','remaining','measured_change')],
                                       [r,target,1-target],atol=1e-12,rtol=0)
        def verify(row,names,values):
            np.testing.assert_allclose([float(row[k]) for k in names.split()],values,rtol=1e-13,atol=0)
        verify(actual,'id Hz steps N G_S Rm Cm drive tau_end_s',[i,hz,count,n,g,rm,cm,-1,rm*cm/b])
        v=raw[pos:pos+count]
        pos+=count
        assert np.isfinite(v).all() and abs(v[-1,2]-1)<1e-10
        verify(actual,'channel_end article_end rho_end v01_end article_v01_end',v[-1])
        def measure(name,z,t=None,nonlinear=False):
            err=abs(z[-1]-target)
            stats=['']*3
            if t is not None:
                e=np.exp(-b*(2*b-1)*t/(rm*cm))
                laws=[-np.expm1(-b*b*t/(rm*cm))/b,2*(1-e)/(2*b-e)]
                delta=z-laws[int(nonlinear)]
                stats=[abs(delta).max(),np.sqrt(np.mean(delta**2)),abs(z-laws[int(not nonlinear)]).max()]
            rows.append(meta+[name,len(z),z[-1],err,err<=cfg['endpoint_tolerance'],*stats])
        for j,(m,links) in enumerate(models):
            row=links[i-1]
            assert row['link']=='resolved'
            verify(row,'id G_S drive Rm_ohm Cm_F',[i,g,-1,rm,cm])
            measure(['Ion System','Neuro Channel'][j],-m[:,i],m[:,0],bool(j))
        t=np.arange(1,count+1)/hz
        measure('NPulseChannel',-v[:,0],t)
        measure('NPulseChannelV01',-v[:,3],t,True)
        measure('Article2022-1',-v[:,1])
        measure('Article2022-2',-v[:,4])
    assert pos==len(raw) and next(old,None) is None
    for a in rows[:6]:
        group=[x for x in rows if x[5]==a[5]]
        print(a[5],sum(x[9] for x in group),*[max(x[j] for x in group) for j in (8,10,12)])
    save('Measurements','id panel ratio N target block samples remaining error pass max_transient rms_transient max_other_law',rows)
    save('Repeatability','folder name bytes sha256_first sha256_second',hashes)
    pixels()
    assert all(x[9] for x in rows)

if __name__=='__main__' and sys.argv[1]=='compare':
    compare(*map(Path,sys.argv[2:]))

if __name__=='__main__' and sys.argv[1]=='cpp':
    cpp(Path(sys.argv[2]).resolve(),Path(sys.argv[3]).resolve(),int(sys.argv[4]) if len(sys.argv)>4 else 1)

def refine(folders):
    results=[]
    hashes=[]
    for factor,folder in zip([1,2,4],folders,strict=True):
        pos=0
        data=np.memmap(folder/'trace1.bin',dtype='<f8',mode='r').reshape(-1,5)
        for mask in ['trace{}.bin','applied{}.csv']:
            path=folder/mask.format(1)
            a,b=digest(path),digest(folder/mask.format(2))
            assert a==b
            hashes.append([factor,path.name,path.stat().st_size,a,b])
        for i,(case,row) in enumerate(zip(cases,read(folder/'applied1.csv'),strict=True),1):
            hz,count=grid(case,factor)
            assert int(row['id'])==i and int(row['Hz'])==hz and int(row['steps'])==count
            b=1+case['N']/case['ratio']
            tau=cfg['membrane_ohm']*cfg['capacity_F']
            y=-data[pos:pos+count]
            pos+=count
            assert np.isfinite(y).all()
            end=max(abs(y[-1,[0,1,3,4]]-1/b))
            assert end<=cfg['endpoint_tolerance']
            t=np.arange(1,count+1)/hz
            e=np.exp(-b*(2*b-1)*t/tau)
            errors=[]
            for col,z in [(0,-np.expm1(-b*b*t/tau)/b),(3,2*(1-e)/(2*b-e))]:
                prev=np.r_[0.,y[:-1,col]]
                expected=prev+b*(1-b*prev)*(2-prev if col else 1)/(hz*tau)
                residual=np.max(abs(y[:,col]-expected))
                assert residual<1e-14
                errors.extend([np.max(abs(y[:,col]-z)),residual])
            results.append([i,factor,hz,end,*errors])
        assert pos==len(data)
        print(factor,np.max(np.array(results[-len(cases):])[:,3:],axis=0))
    save('GridHashes','factor file bytes first second',hashes)
    save('Convergence','id factor Hz max_end linear_error linear_residual nonlinear_error nonlinear_residual',results)
    for k in (4,6):
        x=np.array(results)[:,k].reshape(3,-1)
        print('decreasing',sum(np.all(np.diff(x,axis=0)<0,axis=0)), 'median ratio',np.median(x[:-1]/x[1:],axis=1))

if __name__=='__main__' and sys.argv[1]=='refine':
    refine(map(Path,sys.argv[2:]))

def plot(modern,legacy):
    from PIL import Image,ImageDraw,ImageFont
    im=Image.new('RGB',(1740,640),'white')
    d=ImageDraw.Draw(im)
    dark,blue,orange='#203750','#006f83','#b94918'
    def label(x,y,s,size=23,anchor='mm',c=dark):
        d.text((x,y),s,font=ImageFont.truetype('arialbd.ttf' if size>24 else 'arial.ttf',size),anchor=anchor,fill=c)
    label(44,40,'Потенциал одного ионного канала относительно номинального значения',34,'lm')
    data=read(dest/'Pixels.csv')
    for j,title in enumerate(['А    Один синапс','Б    Несколько синапсов','В    Переходный процесс']):
        left=90+j*570
        label(left,109,title,28,'lm')
        def pt(x,y):return left+438*x,472-310*y
        for y in np.arange(6)/5:
            d.line([pt(0,y),pt(1,y)],'#cfdde2',2)
            label(left-14,pt(0,y)[1],f'{y:g}'.replace('.',','),21,'rm')
        for k,x in enumerate([['0,01','0,1','1','10','100'],list('12345'),[0,2,4,6,8]][j]):
            a,b=pt(k/4,0)
            label(a,b+22,str(x),21)
        label(left+219,543,['Отношение Rs / Rm','Число синапсов N','Время, мс    ·    Rs / Rm = 1, N = 1'][j])
        if j==0:
            d.line([pt(x,1/(1+10**(2-4*x))) for x in np.linspace(0,1,300)],blue,5)
        if j==1:
            for r,color in [(1,blue),(10,orange)]:
                d.line([pt((n-1)/4,r/(r+n)) for n in range(1,6)],color,5)
        if j<2:
            for row in data:
                if row['panel']!='ab'[j]:continue
                x=(np.log10(float(row['ratio']))+2)/4 if j==0 else (int(row['N'])-1)/4
                a,b=pt(x,float(row['read']))
                d.ellipse((a-6,b-6,a+6,b+6),'white',dark,3)
        else:
            for folder,color in [(modern,blue),(legacy,orange)]:
                m=np.loadtxt(folder/'trace1.csv',delimiter=',')
                d.line([pt(t/.008,-v) for t,v in m[:,[0,41]] if t<=.008],color,5)
        label(left,599,['○  Метки из статьи    —  Расчёт','Rs / Rm = 1','Ion System'][j],22,'lm',blue)
        if j:label(left+237,599,['','Rs / Rm = 10','Neuro Channel'][j],22,'lm',orange)
    im.save(dest/'Channel.png')

if __name__=='__main__' and sys.argv[1]=='plot':plot(*map(Path,sys.argv[2:]))
