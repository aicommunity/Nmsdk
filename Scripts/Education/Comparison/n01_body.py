"""N01 v0.1. Observe the input to LTZone independently of its filtered output."""
from n01_nonlinear import out,protocol,relay_events
from campaign import root,table,csv,np,json,sys,Path,hashlib
from matlab_results import digest,events
from inertia import checksum
from itertools import combinations
import gzip

folder='Results/N01-Nonlinear/Body/'
target=root/folder
matlab=root/'MATLAB/Direct'
batches=json.loads(protocol.read_text())['batches']

def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def archive(base):
    src=Path('.lab/NeuroMatlab')
    library='NeuroModelerLibrary.mdl'
    assert digest(base/library)==digest(src/library)
    dest=target/'Signals'
    dest.mkdir(exist_ok=True,parents=True)
    records=[];blocks=[];checks=[]
    prior=rows(matlab/'N01-Repeat.csv')
    for mid in ['003','004','005']:
        series=mid+'-A_tol-0'
        p=matlab/'Ports'/mid
        rel,sha=(p/'source.txt').read_text(encoding='utf-8-sig').splitlines()[:2]
        assert digest(base/rel)==digest(src/rel)==sha
        model=Path(rel).stem
        with (base/(model+'-ports.csv')).open(encoding='utf-8-sig') as f:
            info=list(csv.reader(f))
        for row in info:blocks.append([mid,model,*row,sha,digest(base/library)])
        keys=['stimulus']+[f'x{r[0]}_{i}' for r in info for i in range(4)]
        for key in keys:
            a,b=[base/f'{model}-{trial}-{key}.csv' for trial in [1,2]]
            assert digest(a)==digest(b)
            raw=a.read_bytes()
            records.append([mid,key,len(raw.splitlines()),digest(a),digest(b)])
            (dest/f'{mid}-{key}.csv.gz').write_bytes(gzip.compress(raw,mtime=0))
        for x in rows(p/'ports.csv'):
            cell=x['block'].partition('/')[2].strip()
            if cell=='Two-output Pulse Generator':key='stimulus'
            else:
                sid,=[r[0] for r in info if r[1]==cell]
                key='x'+sid+'_'+x['port']
            old,=[r for r in prior if r['series']==series and r['signal']==x['key']]
            new=digest(base/f'{model}-1-{key}.csv')
            assert new==old['first_sha256']==old['second_sha256'],(model,key)
            checks.append([series,x['key'],key,new])
    assert len(records)==55 and len(checks)==17
    table(folder+'Repeat','source key samples first_sha256 second_sha256',records)
    table(folder+'Blocks','source model sid cell reference gain_block gain model_sha256 library_sha256',blocks)
    table(folder+'Baseline','series old_key new_key sha256',checks)

def signal(mid,key):
    r,=[r for r in rows(target/'Repeat.csv') if r['source']==mid and r['key']==key]
    data=gzip.decompress((target/'Signals'/f'{mid}-{key}.csv.gz').read_bytes())
    assert hashlib.sha256(data).hexdigest()==r['first_sha256']==r['second_sha256']
    t,x=np.loadtxt(data.splitlines(),delimiter=',').T
    assert np.isfinite(x).all() and np.all(np.diff(t)>=0) and len(t)==int(r['samples'])
    return t,x

def compare():
    repeat=rows(out/'Repeat.csv')
    blocks=rows(target/'Blocks.csv')
    pairs=[];times=[];summary=[]
    for b in batches:
        g=b['group'];mid=f"{b['matlab_index']:03d}"
        t,u=signal(mid,'stimulus')
        start=events(t,u,50)
        stop=events(t[t>=start[0]],-u[t>=start[0]],-50)
        assert np.allclose(stop-start,.001,rtol=0,atol=1.e-10)
        for c in b['cases']:
            uid=c['id'];n=c['Ns']
            row,=[r for r in blocks if r['source']==mid and r['cell']==c['matlab_cell']]
            assert float(row['gain'])==1/n and c['properties']['UseAveragePotential']
            signals=[]
            for k in range(4):
                tt,v=signal(mid,f"x{row['sid']}_{k}")
                assert np.array_equal(t,tt)
                signals.append(v)
            body,visual,relay,filt=signals
            me=events(t,relay,50)
            assert np.array_equal(me,events(t,visual,50))
            for hz in b['hz']:
                with np.load(out/f'{g}-{uid}-{hz}.npz') as raw:x=dict(raw)
                hashes=[r['numeric_sha256'] for r in repeat if (r['group'],r['cell'],int(r['Hz']))==(g,uid,hz)]
                assert hashes==[checksum(x)]*2
                end=x['end_s']
                assert abs(t[-1]-end[-1])<1e-10
                expected=np.zeros(len(end))
                for i in np.rint(start*hz).astype(int):expected[i:i+hz//1000]=1
                assert np.array_equal(x['input'],expected),(g,hz)
                def soma(key):
                    return x[key].reshape(len(end),2,n+4)[:,:,4:].sum(axis=(1,2))/n
                assert np.max(abs(soma('ref_channels')-x['ref_body_au']))<1e-12
                pe,ae=relay_events(x,hz)
                assert len(me)==len(pe)==len(ae)
                first=min(me[0],pe[0],ae[0])
                for i,ev in enumerate(zip(me,pe,ae),1):
                    times.append([g,uid,hz,i,*ev,1000*(max(ev)-min(ev))])
                # Evaluate on solver timestamps and keep both time points at discontinuities.
                def sample(y):return np.interp(t,np.r_[0,end],np.r_[0,y])
                for kind,m,p,a in [('body',body,soma('channels'),x['ref_body_au']),
                                    ('filter',filt,x['filter_au'],x['ref_filter_au'])]:
                    data={'MATLAB':m,'PulseLib':sample(p),'NArticleNeuron':sample(a)}
                    stats=[]
                    for left,right in combinations(data,2):
                        v,w=data[left],data[right]
                        d=abs(v-w)
                        bad=np.flatnonzero(d>.0005)
                        worst=d.argmax()
                        pre=d[(t>=start[0])&(t<first-1/hz)]
                        stats.append([d.max(),pre.max()])
                        pairs.append([g,uid,hz,kind,left,right,len(t),d.max(),np.sqrt(np.mean(d*d)),
                                      t[worst],t[bad[0]] if len(bad) else None,len(bad),pre.max(),
                                      abs(v.max()-w.max()),abs(v.min()-w.min()),1000*np.min(abs(me-t[worst]))])
                    maximum,before=np.max(stats,axis=0)
                    summary.append([g,uid,hz,kind,len(me),first,maximum,before,max(abs(p-a)),
                                    1000*max(np.ptp(np.stack([me,pe,ae]),axis=0)),maximum<=.0005])
    assert len(summary)==48 and len(pairs)==144
    table(folder+'Events','group cell Hz event MATLAB_s PulseLib_s Article_s spread_ms',times)
    table(folder+'Pairs','group cell Hz signal left right samples maximum_au rms_au worst_s first_outside_s outside before_au peak_gap_au minimum_gap_au nearest_onset_ms',pairs)
    table(folder+'Comparison','group cell Hz signal spikes first_s maximum_au before_au cpp_all_ticks_au max_edge_ms pass_curve',summary)
    for r in summary:
        if r[2]==32000 and r[3]=='body':print(r[0],r[1],*[round(v,7) for v in r[6:10]])

if __name__=='__main__':
    if len(sys.argv)>1:archive(Path(sys.argv[1]))
    compare()
