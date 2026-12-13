"""N05. Identify the first different sample at each observed internal connection."""
from frame_results import (cells,out,read_rows,label,table,np,Path,sys,protocol,json,checksum)
from frame_results import cut,windows

# Internal potentials are dimensionless. Use the same threshold as for the peak.
tolerance=.0005

def measure(folder):
    expected={(q['group'],int(q['Hz'])):q['numeric_sha256'] for q in read_rows(out/'Repeat.csv')}
    assert len(expected)==30
    rows=[];widths=[];boundaries=[]
    for b in json.loads(protocol.read_text(encoding='utf-8'))['batches']:
        group=b['group'];hz,=b['hz']
        with np.load(folder/group/f'{hz}.npz') as f:raw=dict(f)
        assert checksum(raw)==expected[group,hz]
        def index(mask):
            a=np.flatnonzero(mask)
            return (int(a[0])+1)/hz if len(a) else None
        for uid in cells:
            obj=next(q for q in b['cases'] if q['id']==uid)
            n=obj['Ns'];d=obj['Nd'];size=n+d
            assert obj['properties']['UseAveragePotential']
            lev=raw['N'+uid+'.LTZone.Output'][:,0]
            prev=raw[uid+'.Signal'][:,0]
            assert set(np.unique(lev))==set(np.unique(prev))=={0.,1.}
            on,off=raw['N'+uid+'.LTZone.SwitchOffset'].T
            assert np.array_equal((on>=0).astype(int)-(off>=0).astype(int),np.diff(lev,prepend=0.))
            first=index(lev!=prev)
            ch=raw[uid+'.Channels']
            assert ch.shape[1]==2*size
            soma=(ch[:,d:size]+ch[:,size+d:]).mean(axis=1)
            assert np.max(abs(soma-raw[uid+'.Output'][:,0]))<1.e-12
            key=[group,hz,uid]
            col=np.arange(len(lev))+1
            def record(name,x,y):
                a=np.abs(x-y)
                before=a[col/hz<first] if first is not None else a
                rows.append([*key,name,index(a>tolerance),first,np.max(before),np.max(a),np.sqrt(np.mean(a*a)),np.sum(a>tolerance)])
            def part(name,j):
                pair=[]
                for k,sign in enumerate(['Exc','Inh']):
                    a=raw[f'N{uid}.{name}.{sign}Channel.Output'][:,0]
                    record(name+'.'+sign,a,ch[:,j+k*size])
                    pair.append(a)
                return pair[0]+pair[1]
            if d:part('Dendrite1_'+str(d),0)
            signal=sum(part('Soma'+str(i+1),d+i) for i in range(n))/n
            record('SomaMean',signal,soma)
            begin=np.flatnonzero(on>=0)
            end=np.flatnonzero(off>=0)
            duration=(end-begin[:len(end)])/hz+off[end]-on[begin[:len(end)]]
            assert np.min(duration)>0 and len(end)<=len(begin)<=len(end)+1
            rising=np.flatnonzero(np.diff(lev,prepend=0)>0)
            falling=np.flatnonzero(np.diff(lev,prepend=0)<0)
            assert len(rising)==len(begin) and len(falling)==len(end)
            native_duration=(falling-rising[:len(falling)])/hz
            ref_begin=np.flatnonzero(np.diff(prev,prepend=0)>0)
            ref_end=np.flatnonzero(np.diff(prev,prepend=0)<0)
            ref_duration=(ref_end-ref_begin[:len(ref_end)])/hz
            for impl,flags,offset,rises in [('PulseLib',begin,on,rising),
                                             ('NArticleNeuron',ref_begin,raw[uid+'.Output'][:,2],ref_begin)]:
                t=flags/hz+offset[flags]
                sample=(rises+1)/hz
                assert len(t)==len(sample) and np.all(abs(t-sample)<1./hz+1.e-12)
                for window,lo,hi in windows:
                    localized=cut(t,lo,hi)
                    visible=cut(sample,lo,hi)
                    for i in np.flatnonzero(((t>=lo-1e-11)&(t<hi-1e-11))!=((sample>=lo-1e-11)&(sample<hi-1e-11))):
                        boundaries.append([*key,impl,window,lo,hi,len(localized),len(visible),t[i],sample[i]])
            widths.append([*key,len(begin),len(ref_begin),first,np.sum(lev!=prev),len(duration),
                           np.mean(duration)*1000,np.mean(native_duration)*1000,len(ref_duration),np.mean(ref_duration)*1000])
    table(label+'/Internal','group Hz cell signal first_excess_s first_level_mismatch_s max_before_mismatch_au max_delta_au rms_au samples_above_limit',rows)
    table(label+'/Level','group Hz cell native_count ref_count first_level_mismatch_s unequal_ticks complete_native localized_ms sampled_native_ms complete_ref sampled_ref_ms',widths)
    table(label+'/Boundaries','group Hz cell method window start_s stop_s localized_count sampled_count on_s sampled_s',boundaries)
    print(len(rows),'state comparisons,',len(widths),'pulse width comparisons')

if __name__=='__main__':measure(Path(sys.argv[1]))
