"""High-rate Profile controls with unchanged reference neuron and stimulus."""
from n01_factors import setup,load,run,Path,sys,json,np
from n01_body_fine import record,fine

dest=fine.parent/'Sampling'/'Profile'

def design():
    spec=json.loads((fine/'Grid.json').read_text())
    for b in spec['batches']:
        b['hz']=[256000]
        b['cases'][0]['zone']='NPulseLTZoneProfile'
    spec['method']+=' Change only LTZoneClassName to NPulseLTZoneProfile for the sampling control.'
    return spec

def capture(raw,b,hz):
    old=load(b['group'],b['cases'][0],hz)
    for uid,data in record(raw,b,hz):
        for k in old:
            if k.startswith('ref_') or k in ('end_s','input'):
                np.testing.assert_array_equal(data[k],old[k])
        yield uid,{k:v for k,v in data.items() if not k.startswith('ref_')}

if __name__=='__main__':
    dest.mkdir(exist_ok=True,parents=True)
    spec=dest/'Grid.json'
    spec.write_text(json.dumps(design(),indent=2)+'\n')
    run(Path(sys.argv[1]).resolve(),spec,dest,setup,capture)
