"""All four N02 frequency batches on the same 64 kHz grid."""
from inertia import prepare,traces,run,root,Path,protocol,json,sys
import numpy as np

def checked(raw,b,hz):
    t=np.arange(hz)
    freq=b['cases'][0]['stimulus']['frequency']
    expected=(t < hz*b['duration']) & (t%(hz//freq)<hz//1000)
    assert np.array_equal(raw['PGenerator.Output'][:,0],expected)
    yield from traces(raw,b,hz)

dest=root/'Results/N02-frequency/Grid64'
if __name__=='__main__':
    dest.mkdir(exist_ok=True,parents=True)
    spec=json.loads(protocol.read_text())
    batches=[b for b in spec['batches'] if b['group'].startswith('FF')]
    assert len(batches)==4
    for b in batches:
        b['hz']=[64000]
        assert b['repeat']==2 and b['stop_s']==1
    spec.update(batches=batches)
    path=dest/'Grid.json'
    path.write_bytes((json.dumps(spec,indent=2)+'\n').encode())
    run(Path(sys.argv[1]).resolve(),path,dest,prepare,checked)
