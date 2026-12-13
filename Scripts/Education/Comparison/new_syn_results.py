"""Audit the measured signal path, voltage-free model potentials and generator lag."""
from new_syn import *
from midpoint_results import readrows,events
import gzip

dense=root/'Results/Midpoint/Dense'


def matlab(block,port):
    key,=[r['key'] for r in readrows(dense/'ports.csv')
          if r['block']=='Paper2022/'+block and int(r['port'])==port]
    raw=gzip.decompress((dense/(key+'.csv.gz')).read_bytes())
    assert hashlib.sha256(raw).hexdigest()==next(r['sha256'] for r in readrows(dense/'Repeat.csv') if r['key']==key)
    return np.loadtxt(raw.splitlines(),delimiter=',').T


def compare():
    trace=[]
    wave=[]
    check=[]
    start,=events(*matlab('Distal',1))
    for hz in spec['Hz']:
        pulse,silent=[dict(np.load(out/f'{s}-{hz}.npz')) for s in ['pulse','silent']]
        inp=pulse['PGenerator.Output']
        front=np.flatnonzero(inp)[0]
        assert front==hz//10 and np.array_equal(np.flatnonzero(inp),np.arange(front,front+hz//1000))
        assert not silent['PGenerator.Output'].any()
        assert np.all(inp[front:front+hz//1000]==1)
        for c,profile,mode in cases():
            n=c['Ns']
            tag='N'+c['id']+'.'
            name=c['id'][:-1]
            def series(x):
                return {k[len(tag):]:v for k,v in x.items() if k.startswith(tag)}
            a,b=series(pulse),series(silent)
            def mean(x):
                return sum(x[f'Soma{i}.{s}Channel.Output'] for i in range(1,n+1) for s in ('Exc','Inh'))/n
            u,v=mean(a),a['LTZone.OutputPotential']
            syn=a['Soma1.ExcSynapse1.Output']
            g=a['Soma1.ExcChannel.SumSynapticInput']
            assert syn.max()>0 and not b['Soma1.ExcSynapse1.Output'].any()
            assert np.array_equal(u[:front],mean(b)[:front])
            delta=abs(u-mean(b))
            assert (delta.max()>0)==(mode in [None,2])
            assert (np.any(v!=b['LTZone.OutputPotential']))==(mode in [None,2])
            if mode==2:
                assert np.array_equal(g,syn)
                other=('NOrd' if profile=='factory' else 'NAligned')+str(n)+'.'
                for source in [pulse,silent]:
                    for k,y in series(source).items():
                        if k.endswith('SumSynapticInput'):continue
                        assert np.array_equal(y,source[other+k]),(hz,k)
            if mode in [0,1]:assert not g.any()
            trace.append([hz,n,name,profile,mode,max(syn),max(g) if mode is not None else None,
                          max(delta),u[front-1],max(u[front:]),max(v[front:]),int(sum(np.diff(a['LTZone.Output'])>0))])
            if name!='External':continue
            assert not a['LTZone.Output'].any()
            prev=np.r_[0,v[:-1]]
            lag=max(abs(v-prev-(u-prev)/(.00144*hz)))
            assert lag<1e-14
            m=syn*2e7
            prior=np.r_[0,m[:-1]]
            err=max(abs(m-prior-(inp-prior)/(hz*np.where(inp>0,.001,.005))))
            assert err<1e-14
            ionic=[]
            for i in range(1,n+1):
                for sign,target in [('Exc',-1.),('Inh',.93)]:
                    k=f'Soma{i}.{sign}Channel.'
                    z=a[k+'Output']
                    drive=a[k+'SumSynapticInput']
                    last=np.r_[np.sign(target),z[:-1]]
                    pred=last+(np.r_[0,np.full(len(z)-1,target)]-last*(1+drive*1e7))*(drive+1e-7)/(hz*1e-9)
                    ionic.append(max(abs(z-pred)))
            assert max(ionic)<1e-14,max(ionic)
            check.append([hz,n,err,max(ionic),lag])
            cell=f'S{n}D0'
            t,y=matlab('Fig6_'+cell+'/CSNM LTZone',2)
            offset=np.arange(1,len(u)-front+1)/hz
            assert t[-1]>=start+offset[-1]-1e-10
            refs={'MATLAB':np.interp(offset,t-start,y)}
            if hz<=32000:
                stored=np.loadtxt(root/f'Results/Midpoint/S4/Fig6_S{n}-{cell}-{hz}.csv.gz',delimiter=',',skiprows=1)
                sel=(stored[:,1]>1e-8)&(stored[:,1]<=100+1e-8)
                assert np.max(abs(offset-stored[sel,1]*.001))<1e-12
                refs.update(S4=stored[sel,3],NArticleNeuron=stored[sel,5])
            for signal,value in [('body',u[front:]),('LTZone',v[front:])]:
                for ref,expected in refs.items():
                    diff=abs(value-expected)
                    wave.append([hz,n,signal,ref,max(value),max(expected),max(value)-max(expected),
                                 1000*offset[value.argmax()],1000*offset[expected.argmax()],
                                 max(diff),np.sqrt(np.mean(diff**2)),max(diff)<=.0005])
    return {'Response':('Hz Ns cell profile mode max_external max_channel max_change_au before_au peak_body_au peak_zone_au spikes',trace),
            'Equations':('Hz Ns transmitter_max ionic_max_au generator_max_au',check),
            'Waveforms':('Hz Ns signal reference peak_au ref_peak_au peak_difference_au time_ms ref_time_ms max_au rms_au pass',wave)}


if __name__=='__main__':
    for key,(header,rows) in compare().items():table(folder+'/'+key,header,rows)
