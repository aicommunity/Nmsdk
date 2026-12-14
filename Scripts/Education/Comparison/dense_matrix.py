"""Compare sampled waveforms at identical end times using both adaptive runs."""
from midpoint_results import Stored,events,readrows
from matlab2022 import mapping
from campaign import root,table,np,Path,sys
import hashlib,gzip,shutil

folder='Results/Midpoint/Dense'
out=root/folder
out.mkdir(exist_ok=True)
sim=Stored()
ports={}
if sys.argv[1:]:
    src=Path(sys.argv[1])
    shutil.copyfile(src/'ports.csv',out/'ports.csv')
    meta=[]
    for r in readrows(src/'ports.csv'):
        k=r['key']
        a,b=[(src/f'{i}-{k}.csv').read_bytes() for i in [1,2]]
        assert a==b
        meta.append([k,len(a.splitlines()),hashlib.sha256(a).hexdigest()])
        (out/(k+'.csv.gz')).write_bytes(gzip.compress(a,mtime=0))
    table(folder+'/Repeat','key samples sha256',meta)
hashes={r['key']:r['sha256'] for r in readrows(out/'Repeat.csv')}
for r in readrows(out/'ports.csv'):
    assert r in sim.ports
    k=r['key']
    raw=gzip.decompress((out/(k+'.csv.gz')).read_bytes())
    assert hashlib.sha256(raw).hexdigest()==hashes[k]
    t,u=np.loadtxt(raw.splitlines(),delimiter=',').T
    assert np.all(np.diff(t)>=0) and np.isfinite(u).all()
    ports[r['block'].partition('/')[2],int(r['port'])]=(t,u)
assert len(ports)==38
rows=[]
for group,case,name,port,source,variant in mapping(True):
    if variant!='paper':continue
    for series in ['original','dense']:
        def fetch(label,index):
            return sim.read(label,index) if series=='original' else ports[label,index]
        ts,pulse=fetch(source,1)
        front,=events(ts,pulse)
        assert abs(ts[(ts>front)&(pulse<.5)][0]-front-.001)<1e-10
        tx,u=fetch(name,port)
        if series=='dense': assert max(np.diff(tx))<=1/32000+1e-12
        t=(tx-front)*1000
        for hz in [8000,16000,32000]:
            data=np.loadtxt(root/f'Results/Midpoint/S4/{group}-{case}-{hz}.csv.gz',delimiter=',',skiprows=1)
            x=data[:,1]
            sel=(x>1e-8)&(x<=100+1e-8)
            points=x[sel]
            assert len(points)==hz//10 and points[-1]<=t[-1]+1e-8,(group,hz,len(points),points[-1],t[-1])
            values=[np.interp(points,t,u),data[sel,3],data[sel,5]]
            for label,i,j in [('MP',0,1),('MA',0,2),('PA',1,2)]:
                delta=abs(values[i]-values[j])
                worst=np.argmax(delta)
                rows.append([group,case,series,hz,label,len(points),max(delta),np.sqrt(np.mean(delta**2)),
                             points[worst],int(sum(delta>.0005)),max(delta)<=.0005])
assert len(rows)==648
table(folder+'/Waveforms','group cell solver_grid Hz pair samples maximum_au rms_au worst_ms outside pass',rows)
for s in ('original','dense'):
    for hz in (8000,16000,32000):
        failed=[(r[0],r[1],r[4],round(r[6],7)) for r in rows if r[2:4]==[s,hz] and not r[-1]]
        print(s,hz,len(set(x[:2] for x in failed)),failed if s=='dense' else '')

reset=[]
front,=events(*ports['Stimulus',1])
tx,u=ports['IaF',1]
t=(tx-front)*1000
jump,=t[1:][(np.diff(u)<-.02)&(t[1:]>0)]
for hz in [8000,16000,32000]:
    base=np.loadtxt(root/f'Results/Midpoint/S4/Fig5-IaF-{hz}.csv.gz',delimiter=',',skiprows=1)
    alt=np.loadtxt(root/f'Results/Midpoint/Sampling/Grid-midpoint-{hz}.csv.gz',delimiter=',',skiprows=1)
    cols=[0,1,2,5,6,7]
    assert np.array_equal(base[:,cols],alt[:,cols])
    for label,data in [('S4',base),('IaFMidpoint',alt)]:
        sel=data[:,1]>1e-8
        pts=data[sel,1]
        assert len(pts)==hz//10
        m=np.interp(pts,t,u)
        p=data[sel,3]
        a=data[sel,5]
        drop,=pts[1:][np.diff(p)<-.02]
        spread=np.ptp(np.stack([m,p,a]),axis=0)
        i=np.argmax(spread)
        reset.append([hz,label,jump,drop,pts[i],m[i],p[i],a[i],spread[i],sum(spread>.0005)])
table(folder+'/Reset','Hz channel matlab_reset_ms pulse_drop_ms worst_ms matlab_au native_au reference_au spread_au outside',reset)
