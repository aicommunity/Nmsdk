"""Production console controls with a finite, independent project limit."""
import sys
import hashlib
from iaf_controls import config, levels, load, np
from parallel_parents import write

from pathlib import Path
import psutil, subprocess as sp
def call(exe, d, args):
    with (d/'run.log').open('wb') as log:
        with sp.Popen([str(exe),'-c',str(d/'project.ini'),*args],cwd=exe.parent,
                      creationflags=sp.CREATE_NO_WINDOW,stdout=log,stderr=sp.STDOUT) as proc:
            try:
                owner=psutil.Process(proc.pid)
                start=owner.create_time()
            except psutil.NoSuchProcess:
                return proc.wait()
            try:
                return proc.wait(timeout=25)
            except sp.TimeoutExpired:
                if (proc.poll() is None and owner.is_running() and owner.pid==proc.pid
                        and Path(owner.exe()).samefile(exe) and owner.create_time()==start):
                    proc.terminate()
                    proc.wait()
                raise


def check(exe, base, version):
    binary=hashlib.sha256(exe.read_bytes()).hexdigest()
    cases=[([],40), (['-t','0.01'],20), (['--calc-time','1e-2'],20),
           (['-t','0,01'],20), (['--calc-time','+1,0e-2'],20),
           (['--calc-time=0.01'],20), (['--calc-time=0,01'],20), (['-t0.01'],20), (['-t=0,01'],20)]
    cases.extend((['-t',v],0) for v in ['0','-0.01','0.01s','nan','1e-999','1e999','0,0.1','1 2'])
    if version=='selected':
        cases.extend((['--calc-time',v],0) for v in ['inf','-inf','+nan','', '++1'])
    result=[]
    values=levels()
    for i,(args,expected) in enumerate(cases):
        d=base/version/str(i)
        config(d,2000,values)
        p=d/'project.ini'
        src=p.read_bytes()
        tag=b'<MaxCalculationModelTime>0<'
        assert src.count(tag)==1
        p.write_bytes(src.replace(tag,b'<MaxCalculationModelTime>0.02<'))
        code=call(exe,d,['-s',*args,'-x'])
        diagnostic=b'Invalid --calc-time' in (d/'run.log').read_bytes()
        count=0
        digest=''
        if (d/'StatisticLog/PGenerator.Output.txt').exists():
            pulse=load(d,'PGenerator.Output')
            count=len(pulse)
            assert np.allclose(pulse[:,1],np.arange(count)/2000,rtol=0,atol=1e-12)
            digest=hashlib.sha256(pulse.tobytes()).hexdigest()
        ok=(count==expected and code==(0 if expected else 2) and (bool(expected) or diagnostic))
        print(version,repr(args),code,count,diagnostic,ok,flush=True)
        result.append([version,i,' '.join(args),expected,code,count,diagnostic,ok,digest,binary])
    return result


if __name__=='__main__':
    base=Path(sys.argv[1]).resolve()
    base.mkdir(exist_ok=False)
    rows=[]
    for version,exe in zip(('before','selected'),sys.argv[2:],strict=True):
        rows.extend(check(Path(exe).resolve(strict=True),base,version))
    assert all(r[7] for r in rows if r[0]=='selected')
    assert all(len({r[8] for r in rows if r[5]==n})==1 for n in (20,40))
    write('Console-Duration','version case args expected_samples code samples diagnostic pass pulse_sha256 console_sha256',rows)
