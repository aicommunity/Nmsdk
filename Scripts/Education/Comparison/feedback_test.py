"""Pair ordinary and direct feedback builds, holding the Euler update fixed."""
from single_feedback import simulate,folder,root,table,np
from buffered import capture
from pathlib import Path
import sys,shutil,hashlib

source,base,binpath=map(Path,sys.argv[1:])
out=root/folder/'Direct'
out.mkdir(parents=True,exist_ok=True)
rows=[]
for hz in (8000,16000,32000,64000):
    for stage in (0,1,2):
        label=f'{hz}-S{stage}'
        with np.load(out.parent/(label+'.npz')) as file:
            prior=dict(file)
        for mode,delay in [('Stored',2),('Direct',1)]:
            exe=(binpath/(mode+'TestConsole.exe')).resolve(strict=True)
            for trial in (1,2):
                d=base/label/mode/str(trial)
                d.mkdir(parents=True)
                for f in ('project.ini','Model_00.xml','Parameters_00.xml','Interface.xml'):
                    shutil.copyfile(source/label/'1'/f,d/f)
                raw=capture(exe,d,hz//5,in_memory=True)
                assert raw.keys()==prior.keys()
                for k,v in raw.items():
                    if mode=='Stored' or stage==2 or not k.startswith('NSingle.'):
                        assert np.array_equal(v,prior[k]),(label,k,mode)
                if trial==1:
                    first=raw
                    if mode=='Direct':np.savez_compressed(out/(label+'.npz'),**raw)
                else:
                    for k,v in raw.items():assert np.array_equal(v,first[k])
                level=raw['NSingle.LTZone.Output'][:,0]
                potential=raw['NSingle.LTZone.OutputPotential'][:,0]
                err=None
                if stage==1:
                    x,y=simulate(hz,'Euler',delay,raw['PGenerator.Output'][:,0],1)
                    err=max(abs(potential-x))
                    assert np.array_equal(level,y) and err<1e-12,(label,mode,err)
                edge=np.diff(level,prepend=0)
                edge[:hz//10]=0
                on=np.flatnonzero(edge>0)
                off=np.flatnonzero(edge<0)
                assert len(on)==len(off)>1
                rows.append([hz,stage,mode,trial,len(on),on[0],off[0],
                             potential[off[0]],potential[off[0]+1],min(potential[on[0]:on[1]]),
                             err,hashlib.sha256(exe.read_bytes()).hexdigest()])
            print(label,mode,len(on),flush=True)
table(folder+'/Direct/Results','Hz stage build trial count first_on first_off at_off next minimum python_error_au console_sha256',rows)
