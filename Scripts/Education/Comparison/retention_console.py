"""Additional resolution for individual N02 ionic channel outputs."""
import json,sys
from pathlib import Path
import multistate as ms

if __name__=='__main__':
    dest=ms.out/'Retention'
    dest.mkdir(exist_ok=True)
    spec=json.loads(ms.protocol.read_text())
    for batch in spec['batches']:
        batch['hz']=[64000]
    protocol=dest/'Grid.json'
    protocol.write_bytes((json.dumps(spec,indent=2)+'\n').encode())
    ms.inertia.run(Path(sys.argv[1]).resolve(),protocol,dest,ms.setup,ms.collect)
