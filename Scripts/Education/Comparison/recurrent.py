"""Coupled N05 UNet components. Treat the two readings of CEUR Fig. 10 separately."""
from campaign import read,json,sys,Path,root,np
import inertia
import legacy_networks as legacy
import midpoint

out=root/'Results/Recurrent'
protocol=root/'Experiments/Recurrent.json'

def design():
    batches=[]
    for period,tag,origin in [(50,'20','original N05 port 1'),(20,'50','figure 10 caption'),
                              (35,'T35','diagnostic only: nearest integer ms to period inferred from tick labels')]:
        for k in [0,1,2]:
            source=json.loads(legacy.spec.read_text())['batches']
            b=next(c for c in source if c['group']==f'N05F20K{k}')
            f=1000/period
            b.update(group=f'T{period}K{k}',frequency=f,kind='recurrent',period_ms=period,origin=origin,
                     hz=[8000,16000,32000]+([64000,128000] if period==20 else []),mode='A' if tag=='20' and k else f'B_{tag}'+('' if k else '_open'))
            for c in b['cases']:
                c['properties']['ZeroInitialChannels']=True
                c['stimulus']['frequency']=f
            batches.append(b)
    data=dict(revision='38938b6858dd26b4492f1f8e1c2b08bcbcd611a0',source='N05 Reflexive inhibition/MN_Renshow_system.mdl',
        publication='CEUR-WS Vol-1452 paper 1 (2015), figures 8–10',
        derivation='legacy-networks.json N05. Motor dendrite tip excitation ksi=0.2 and return inhibition at the same tip. Motor drives Renshaw soma (ksi=2). k=0 disconnects only the return. k=1,2 identify parallel loops in N05.',
        initial='Ionic and synaptic integrators, relay, filter at zero. Potentials dimensionless, time s except period_ms, electrical parameters in SI.',
        method='PulseLib S4 + T=0.005 and NArticleNeuron RK4. Outputs connected by level, not interpolated across components. MATLAB original ode45 and RelTol=1e-7 control.',
        measurement='From actual input through t<1 s. Count localized events, separately compare sampled levels, latency tolerance 0.25 ms, mean interspike frequency tolerance 1%. Check input amplitude and all edges. Compare rate ratios separately from absolute times.',
        signals='input, both levels, event offsets, filter, soma mean, motor feedback conductance, corresponding reference states',
        batches=batches)
    protocol.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')

def prepare(d,b,hz):
    legacy.prepare(d,b,hz)
    tree=read(d/'Model_00.xml')
    midpoint.configure(tree,b,hz,4,align_delay=True)
    midpoint.store_pair(tree,d)

def traces(raw,b,hz):
    for uid,q in inertia.traces(raw,b,hz):
        q['ref_level']=raw[uid+'.Signal'][:,0]
        n=3 if uid=='Motor' else 1
        q['body_au']=sum(raw[f'N{uid}.Soma{j}.{s}Channel.Output'][:,0]
                         for j in range(1,n+1) for s in ['Exc','Inh'])/n
        t=q['end_s'];a=q['input']
        idx=np.flatnonzero(np.diff(a,prepend=0)>0)
        expected=np.arange(150,1000,b['period_ms'])*hz//1000
        assert np.array_equal(idx,expected),(b['group'],hz,idx,expected)
        assert np.array_equal(np.flatnonzero(np.diff(a,prepend=0)<0),idx+hz//1000)
        assert set(np.unique(a))=={0.,1.}
        if uid=='Motor':
            for j,s in enumerate(['Exc','Inh']):
                q[s+'_mid_S']=raw[f'NMotor.Dendrite1_3.{s}Synapse1.Output'][:,0]
                q[s+'_ref_S']=raw['Motor.Conductance'][:,j*6]
            for key in ['Inh_mid_S','Inh_ref_S']:
                assert bool(q[key].max()>0)==bool(b['return_ksi'])
        yield uid,q

if __name__=='__main__':
    if sys.argv[1]=='design':design()
    else:inertia.run(Path(sys.argv[1]).resolve(),protocol,out,prepare,traces)
