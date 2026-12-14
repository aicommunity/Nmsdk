"""One-factor N01 comparisons against the original 32 kHz UNet runs."""
from copy import deepcopy
from n01_body_study import target,cases,load,batches
from n01_nonlinear import prepare,traces,midpoint
from inertia import run,read,setp,json,Path,sys,np

dest=target/'Factors'
changes={'Profile':{},'OpenLoop':{'FeedbackCoefficient':0.},
         'GridEnd':{'LocateEvents':False},'Euler':{'IntegrationMethod':1},'FourSteps':{'Substeps':4}}

def design():
    spec=dict(origin='Experiments/N01-Nonlinear.json and Results/N01-Nonlinear at 32000 Hz',
              method='Separate pairs on one input. Profile changes only the native LTZone. OpenLoop sets both feedback gains to zero. GridEnd, Euler and FourSteps change only NArticleNeuron.',
              units='Time in seconds, original dimensionless N01 potentials',
              initial='All ionic integrators zero, generator and transmitter zero, relay off',
              signals='Average soma, LTZone filter, relay, localized onsets, input',
              measurement='No time shift. Compare complete traces on C++ clocks and onset times in milliseconds.',
              batches=[])
    for g,uid in cases:
        b,=[deepcopy(x) for x in batches if x['group']==g]
        orig,=[c for c in b['cases'] if c['id']==uid]
        b.update(hz=[32000],baseline=uid,cases=[])
        for name,params in changes.items():
            c=deepcopy(orig)
            c['id']=name
            c['properties'].update(params)
            c['zone']='NPulseLTZoneProfile' if name=='Profile' else 'NPulseLTZoneMidpoint'
            b['cases'].append(c)
        spec['batches'].append(b)
    return spec

def setup(d,b,hz):
    prepare(d,b,hz)
    tree=read(d/'Model_00.xml')
    comp=tree.find('Model/Components')
    for c in b['cases']:
        uid=c['id']
        n=comp.find('N'+uid)
        setp(n,LTZoneClassName=c['zone'])
        n.find('Components/LTZone').set('Class',c['zone'])
        assert float(n.findtext('Components/Soma1/Parameters/FeedbackGain'))==c['properties']['FeedbackCoefficient']
        assert float(comp.findtext(uid+'/Parameters/FeedbackCoefficient'))==c['properties']['FeedbackCoefficient']
    midpoint.store_pair(tree,d)

def record(raw,b,hz):
    base=load(b['group'],dict(id=b['baseline'],Ns=1),hz)
    for uid,data in traces(raw,b,hz):
        assert np.array_equal(data['input'],base['input'])
        # The four upstream segments of the native model have no feedback links.
        idx=[0,1,2,3,5,6,7,8]
        assert np.array_equal(data['channels'][:,idx],base['channels'][:,idx])
        if uid=='Profile':
            for key in ['ref_body_au','ref_filter_au','ref_event','ref_offset_s','ref_level','ref_channels']:
                assert np.array_equal(data[key],base[key]),(key,uid)
        if uid not in ('Profile','OpenLoop'):
            for key in ['channels','on_s','off_s','level','filter_au']:
                assert np.array_equal(data[key],base[key]),(key,uid)
        data['body_au']=data['channels'][:,4]+data['channels'][:,9]
        assert np.max(abs(data['ref_body_au']-data['ref_channels'][:,4]-data['ref_channels'][:,9]))<1e-12
        yield uid,{k:data[k] for k in ['end_s','input','body_au','ref_body_au','filter_au','ref_filter_au',
                                      'on_s','off_s','ref_event','ref_offset_s','level','ref_level']}

if __name__=='__main__':
    dest.mkdir(exist_ok=True,parents=True)
    spec=dest/'Grid.json'
    spec.write_text(json.dumps(design(),indent=2)+'\n')
    run(Path(sys.argv[1]).resolve(),spec,dest,setup,record)
