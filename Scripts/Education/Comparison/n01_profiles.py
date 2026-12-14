"""N01 profile control, same UNet layout and input conditions as the 11 baseline cases."""
from n01_factors import dest,setup,batches,load,read,run,traces,deepcopy,json,np,Path,sys
from inertia import checksum
from n01_body import rows

folder=dest/'All'
def design():
    spec=deepcopy(batches)
    for b in spec:
        b['hz']=[32000]
        for c in b['cases']:c['zone']='NPulseLTZoneProfile'
    return dict(batches=spec,origin='Experiments/N01-Nonlinear.json. Constant protocol except LTZoneClassName.',
                method='NPulseLTZoneProfile on NPulseChannelV01Midpoint. Article RK4 with event localization.',
                initial='Zero ionic currents, zero transmitter, zero filter and relay off.',
                units='Time in seconds, original dimensionless scale of N01.',
                signals='Input, soma, generator filter, events and levels. Reference values checked against baseline before reuse.',
                measurement='Absolute body and filter errors at solver times, all C++ ticks, timing of each spike.')

def record(raw,b,hz):
    for c,(uid,x) in zip(b['cases'],traces(raw,b,hz),strict=True):
        assert c['id']==uid
        baseline=load(b['group'],c,hz)
        n=c['Ns']
        for k in ['input','end_s','g_mid','ref_body_au','ref_channels','ref_level','ref_filter_au','ref_event','ref_offset_s']:
            assert np.array_equal(baseline[k],x[k]),(b['group'],uid,k)
        for k in [0,1,2,3]:
            assert np.array_equal(baseline['channels'][:,[k,k+4+n]],x['channels'][:,[k,k+4+n]])
        x['body_au']=x['channels'].reshape(len(x['input']),2,n+4)[:,:,4:].sum(axis=(1,2))/n
        selected={k:x[k] for k in ['end_s','input','body_au','filter_au','on_s','off_s','level']}
        prior=dest/f"{b['group']}-Profile-{hz}.npz"
        if prior.exists() and uid==('Small1' if b['group']=='SimpleNeuronTest' else 'Small4'):
            with np.load(prior) as old:
                assert all(np.array_equal(v,old[k]) for k,v in selected.items())
        yield uid,selected

if __name__=='__main__':
    folder.mkdir(exist_ok=True,parents=True)
    spec=folder/'Grid.json'
    spec.write_text(json.dumps(design(),indent=2)+'\n')
    run(Path(sys.argv[1]).resolve(),spec,folder,setup,record)
