"""Analytical subthreshold checks across real channels and synapses of one segment."""
from campaign import table,np,load,Path,sys,deepcopy,exe
from midpoint import out,prepare,batches,capture
import gzip

def run(base):
    b=deepcopy(next(b for b in batches if b['group']=='Fig6_S1'))
    c=b['cases'][0]
    assert c['id']=='S1D0' and c['Mode']==1 and c['Gain']==1
    c['stimulus']['start']=.1
    b['cases']=[c]
    rows=[]
    for stage in range(5):
        d=base/f'S{stage}'
        hz=8000
        prepare(d,b,hz,stage,detail=True)
        capture(exe,d,hz//5)
        def get(name):return load(d,name)[:,2]
        prefix='NS1D0.Soma1.'
        pulse=get('PGenerator.Output')
        j=np.arange(len(pulse))
        assert np.array_equal(pulse,(j>=800)&(j<808))
        t=(j+1)/hz
        g=get(prefix+'ExcSynapse1.Output')
        neg=get(prefix+'ExcChannel.Output')
        pos=get(prefix+'InhChannel.Output')
        soma=get('NS1D0.LTZone.OutputPotential')
        v=get('S1D0.Output')
        assert np.max(np.abs(neg+pos-soma))<2.e-15
        assert not get('NS1D0.LTZone.Output').any()
        sample=(j+(.5 if stage else 1))/hz-.1
        exact=(1.-np.exp(-np.clip(sample,0,.001)/.001))*np.exp(-np.maximum(sample-.001,0)/.005)/2.e7
        # The positive branch is passive for the full run, the negative
        # branch is passive before t=0.1. Initial ionic states are zero.
        elapsed=np.maximum(0,(j+int(stage==4))/hz)
        relax=1.-np.exp(-elapsed/.01)
        passive=max(abs(pos-.93*relax))
        passive_neg=max(abs(neg[:800]+relax[:800]))
        eg=max(abs(g-exact))
        if stage:assert eg<1.e-19,eg
        if stage>=2:assert max(passive,passive_neg)<1.e-12,(stage,passive,passive_neg)
        assert abs(neg[0]-(-relax[0]))<1.e-12
        if stage==4:assert max(abs(soma[800:]-v[800:]))<.00005
        rows.append([stage,hz,g[800],exact[800],eg,neg[0],pos[0],passive_neg,passive,
                     max(soma[800:]),max(v[800:]),max(abs(soma[800:]-v[800:]))])
        with (out/f'Channels-S{stage}.csv.gz').open('wb') as fh:
            with gzip.GzipFile(filename='',fileobj=fh,mode='wb',mtime=0) as z:
                np.savetxt(z,np.column_stack([t,pulse,g,exact,neg,pos,soma,v]),delimiter=',',fmt='%.17g',
                           header='end_s,input,g_S,analytic_g_S,negative_au,positive_au,body_au,rk4_au',comments='')
        print(stage,eg,passive,rows[-1][-1],flush=True)
    table('Results/Midpoint/Channels','stage Hz g_first_S g_first_analytic_S max_g_error_S neg_first_au pos_first_au passive_neg_error_au passive_pos_error_au peak_au rk4_peak_au max_rk4_error_after_stimulus_au',rows)
if __name__=='__main__':run(Path(sys.argv[1]).resolve())
