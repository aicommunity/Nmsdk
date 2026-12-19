"""Reproduce the diagnostics from the previous archive and 63 independent processes."""
from pathlib import Path
import sys,zipfile,hashlib,io
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from metrics import rows,graphs,trace,peaks,metrics,work,keys,shape,json,csv,math,statistics
from collect import out,table,save
from run_matrix import sha
dst=out.parent/'Mechanism'
dst.mkdir(exist_ok=True)
root=work/'Mechanism2'
old=out/'III'
ref=zipfile.ZipFile(old/'observations.zip')
index=json.loads(ref.read('index.json'))
def raw(name):
    data=ref.read(index['duplicates'].get(name,name))
    assert hashlib.sha256(data).hexdigest()==index['sha256'][name]
    return data
prior={(r['key'],r['mode']):r for r in json.loads((old/'results.json').read_text()) if r['rep']==1}
unit=prior['22','A']['unit_amp']
def iteration(k,m):
    path=f'{k}-{m}-1/iterations.csv'
    it=[]
    for row in csv.reader(io.StringIO(raw(path).decode())):
        n,time,*v=map(float,row)
        d,s,tp,a,goal,ds,ss=[v[j::7] for j in range(7)]
        it.append(dict(iteration=int(n),time=time,D=d,S=s,amp=a,target=goal,dStatus=ds,sStatus=ss,peakTimes=tp))
    return it

def components():
    components=[]
    dt=.0005
    k=.01/(86e6*1e-9)
    for name in ['unit','square','unitRC','squareRC']:
        p=root/('22-B-'+name)
        source=rows(p/'channel.csv')[:1333]
        seg=rows(p/'segment.csv')
        assert len(seg)==len(source)==1333
        assert [x[0] for x in seg if x[1]>0]==[289,290]
        assert graphs(p)[0]==graphs(p)[2]
        r=graphs(p)[0][0][5]
        for x in source:
            t,original,g,inp,before,after,tau,factor=x
            assert abs(before+(inp-before*factor)*dt/tau-after)<1e-14
            if 'square' in name:assert g==(1/86e6 if t in (289,290) else 0.)
            else:assert g==original
        def peak(v,j,offset=0):
            a,n=max((x[j]+offset,x[0]) for x in v[288:])
            return a,n
        channel,tc=peak(source,5,1)
        dend,td=peak(seg,2)
        soma,ts=peak(seg,3)
        assert soma==peaks(p)[1]['a'][0]
        if name=='unit':assert soma==unit
        components.append(dict(case=name,R=r,effective_R=(source[288][7]-1)/source[288][2],
            area_ms=sum(x[2]*86e6 for x in source)*.5,
            channel=channel,channel_tick=tc,segment=dend,segment_tick=td,soma=soma,soma_tick=ts,
            ideal=k*(1-math.exp(-.001/.01)),euler=k*(1-(1-dt/.01)**2)))
    table(dst/'component.csv',components)

def study():
    result=[];per=[];data=[];archive=[]
    for k in keys:
        a=prior[k,'A']
        for m in ['A','C','D','DS','DT','DSstrong']+(['partial','near'] if k in ['22','37','111'] else []):
            if m in ['A','C']:
                r=prior[k,m]
                t=iteration(k,m)
            else:
                p=root/(k+('-A-' if m=='near' else '-C-')+m)
                r=metrics(p,unit)
                t=trace(p)
                graph=graphs(p)
                rec=rows(root.joinpath(k+'-C-D','recommend.csv'))
                expD=[int(x[7]) if m!='partial' or x[15] else 1 for x in rec]
                expS=([max(1,int(x[9])) for x in rec] if m in ('DS','DSstrong')
                      else [max(1,x-2) for x in a['final']['S']] if m=='near' else [1]*5)
                assert r['initial']==dict(D=expD,S=expS),(k,m,r['initial'])
                for row in graph[0]:
                    assert row[5:7]==[1e7,1e-9]
                    if row[1]==row[2]:
                        n=int(row[3])
                        assert row[9::2]==[86e6]+[86e6 if m=='DSstrong' else 1e9]*(n-1)
                        if row[2]>1:assert row[4]==(unit if m!='DT' else rec[int(row[0])-1][12])
                archive.append(dict(variant=m,record=r))
            ok=r['state']=='complete'
            settle=[];dl=[];sl=[]
            for j in range(4):
                stop=lambda field:1+max([x['iteration'] for x in t if x[field][j]] or [0])
                d=stop('dStatus');s=stop('sStatus')
                dl.append(d if d<=len(t) else None)
                sl.append(s if s<=len(t) else None)
                settle.append(max(d,s) if max(d,s)<=len(t) else None)
                per.append(dict(pattern=k,variant=m,input=j+1,D0=t[0]['D'][j],S0=t[0]['S'][j],
                    Dend=r['final']['D'][j],Send=r['final']['S'][j],stopD=dl[j],stopS=sl[j],stop=settle[j],
                    first_peak=t[0]['amp'][j],last_peak=t[-1]['amp'][j],last_goal=t[-1]['target'][j],
                    last_D_status=t[-1]['dStatus'][j],last_S_status=t[-1]['sStatus'][j]))
            if ok:assert None not in settle and max(settle)==len(t),(k,m,settle)
            result.append(dict(pattern=k,variant=m,outcome=r['state'],iterations=len(t),train_s=r['train_s'],
                speed=a['train_s']/r['train_s'] if ok else None,savings=1-r['train_s']/a['train_s'] if ok else None,
                D_stop=max(dl) if None not in dl else None,S_stop=max(sl) if None not in sl else None,
                lag_ms=r.get('max_ms'),rel_error=r['unit']['relmax'] if ok else None,spike=r.get('spike'),
                distanceD=max(abs(x-y) for x,y in zip(r['initial']['D'],a['final']['D'])),
                distanceS=max(abs(x-y) for x,y in zip(r['initial']['S'],a['final']['S'])),
                finalD=r['final']['D'],finalS=r['final']['S']))
            if k=='22':
                for x in t:
                    data.append(dict(variant=m,iteration=x['iteration'],D=x['D'][2],S=x['S'][2],
                                     amp=x['amp'][2],goal=x['target'][2]))
    table(dst/'runs.csv',result);table(dst/'inputs.csv',per);table(dst/'path22.csv',data)
    save(dst/'measured.json',archive)
    for m in ['A','C','D','DS','DT','DSstrong','partial','near']:
        sub=[r for r in result if r['variant']==m and r['outcome']=='complete']
        if not sub:continue
        print(m,len(sub),sum(x['spike'] for x in sub),sum(x['speed']>1 for x in sub),
              {field:round(statistics.median(r[field] for r in sub),5) for field in
              ['iterations','train_s','speed','savings','lag_ms','rel_error','D_stop','S_stop']})
    return result

def store():
    for part in ['iterations.csv','graph.csv','wave.csv','channels.csv']:
        assert raw('22-C-1/'+part)==(root/'22-C-native'/part).read_bytes()
    folders=list(root.glob('*/result.json'))
    assert len(folders)==63,len(folders)
    with zipfile.ZipFile(dst/'observations.zip','w',zipfile.ZIP_DEFLATED) as z:
        for record in sorted(folders):
            assert json.loads(record.read_text())['exe']==sha(root/'runtime/APValidation.exe')
            for f in sorted(record.parent.iterdir()):
                if f.suffix in ('.csv','.json') and f.stat().st_size:z.write(f,f.relative_to(root))
if __name__=='__main__':
    components();study();store()
