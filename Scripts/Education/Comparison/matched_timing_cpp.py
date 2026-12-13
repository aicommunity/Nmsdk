"""Additional independent runs of the FFCharacteristic 50 Hz experiment."""
from inertia import prepare,traces,run,root,Path,protocol,json,sys
import numpy as np

def checked(raw,b,hz):
    t=np.arange(hz)
    expected=(t%(hz//50)<hz//1000).astype(float)
    assert np.array_equal(raw['PGenerator.Output'][:,0],expected)
    yield from traces(raw,b,hz)

if __name__=='__main__':
    dest=root/'Model-History/Timing'
    dest.mkdir(exist_ok=True,parents=True)
    spec=json.loads(protocol.read_text())
    batch,=[b for b in spec['batches'] if b['group']=='FF50']
    batch['hz']=[32000,64000,128000,256000]
    spec.update(batches=[batch],control='1 s, 50 rectangular pulses, four cells, all inputs checked on every tick. Matched timing study.')
    path=dest/'Grid.json'
    path.write_bytes((json.dumps(spec,indent=2)+'\n').encode())
    run(Path(sys.argv[1]).resolve(),path,dest,prepare,checked)
