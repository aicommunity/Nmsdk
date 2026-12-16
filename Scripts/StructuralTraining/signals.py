"""Extract one calibrated Learner trace, preserving original time, voltage and spike values."""
from pathlib import Path
import struct,sys,json
archive=Path(sys.argv[1])
meta=json.loads((archive/'experiment.json').read_text(encoding="utf-8-sig"))
assert meta["fullTraces"]
with (archive/'traces.bin').open('rb') as binary:
    def unpack(fmt):
        fmt='>'+fmt
        return struct.unpack(fmt,binary.read(struct.calcsize(fmt)))
    for i in range(len(meta["history"])+len(meta["responses"])):
        n,=unpack("I")
        assert 0<=n<=1000000,n
        data=[]
        for _ in range(n):
            t,u,spike=unpack("ddd")
            data.append((t,u,spike))
            for j in range(7):
                k,=unpack("I")
                assert k<=100000
                binary.seek(k*8,1)
        if i>=len(meta['history']) and data and max(p[2] for p in data)>0:break
    else:raise ValueError("No output spikes")
    print(i,len(data),[max(p[c] for p in data) for c in range(3)])
    Path(sys.argv[2]).write_text('time_s,sum_V,output\n'+''.join(','.join(map(str,p))+'\n' for p in data))
