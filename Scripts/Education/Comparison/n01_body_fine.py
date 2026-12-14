"""N01 convergence control for single-pulse, repeated and inhibited inputs."""
from n01_nonlinear import prepare,traces,protocol,out
from inertia import run,json,Path,sys
from n01_body import target

fine=target/'Fine'
def record(raw,b,hz):
    for uid,data in traces(raw,b,hz):
        n=b['cases'][0]['Ns']
        data['body_au']=data['channels'].reshape(len(data['end_s']),2,n+4)[:,:,4:].sum(axis=(1,2))/n
        yield uid,{k:data[k] for k in ['end_s','input','body_au','ref_body_au','filter_au','ref_filter_au',
                                      'on_s','off_s','ref_event','ref_offset_s','level','ref_level']}

if __name__=='__main__':
    spec=json.loads(protocol.read_text())
    spec['batches']=[b for b in spec['batches'] if b['group']!='LargeNeuron']
    for b in spec['batches']:
        b['hz']=[64000,128000,256000]
        if b['group']!='SimpleNeuronTest':
            b['cases']=[c for c in b['cases'] if c['id']=='Small4']
        assert len(b['cases'])==1 and b['cases'][0]['Ns']==1
    spec['signals']='Input, body and generator potentials, levels and switching times.'
    spec['method']=spec['method'].replace('MATLAB A original solver','MATLAB ode45 RelTol 1e-7')
    fine.mkdir(exist_ok=True,parents=True)
    file=fine/'Grid.json'
    file.write_text(json.dumps(spec,indent=2)+'\n')
    run(Path(sys.argv[1]).resolve(),file,fine,prepare,record)
