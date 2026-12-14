"""Compare ordinary console outputs before and after the reference diagnostic fix."""
from check_descriptions import projects, samples, execute
from verified_map import rows
from campaign import Path, sys, np, table, hashlib
import shutil
from wiring_replay import prepare


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare(base,old,new):
    frequencies={r['project'].split('/')[-1]:int(r['Hz']) for r in rows('Verified-Map.csv')}
    counts={r['project']:int(r['samples']) for r in rows('Results/Wiring-Replay.csv')}
    hashes=[digest(old),digest(new)]
    assert hashes[0]!=hashes[1]
    result=[]
    for src in projects():
        name=src.name
        duration=counts[name]/frequencies[name]
        recorder=src.parent.name=='ModelComparison'
        keys=[r['key'].rsplit('.',1) for r in rows('Results/Wiring-Replay.csv')
              if r['project']==name and r['cycle']=='0']
        sets=[]
        for i,app in enumerate([old,new]):
            d=base/('recorded' if recorder else '')/name/str(i)
            log=d/'run.log'
            if not (d/'verified').exists():
                d.mkdir(parents=True)
                for f in ('project.ini','Model_00.xml','Parameters_00.xml','Interface.xml','README.md'):
                    shutil.copyfile(src/f,d/f)
                if recorder:prepare(d,samples/'Article2022/Fig5',keys)
                execute(app,d,['-s','-t',str(duration),'-x'],log)
                (d/'verified').write_text(hashes[i])
            assert (d/'verified').read_text()==hashes[i]
            signals={}
            for f in sorted((d/'StatisticLog').rglob('*.txt')):
                data=np.loadtxt(f,ndmin=2)
                assert np.isfinite(data).all() and len(data)>0
                signals[f.relative_to(d).as_posix()]=(len(data),data.shape[1],hashlib.sha256(data.tobytes()).hexdigest())
            sets.append(signals)
        assert sets[0] and sets[0]==sets[1],(name,list(sets[0])[:2],list(sets[1])[:2])
        expected={'.'.join(k) for k in keys}
        if not recorder:expected.add('PGenerator.Output')
        assert expected=={Path(key).stem for key in sets[0]},name
        for key,(n,width,sha) in sets[0].items():
            # Historical project clocks may truncate a fractional microsecond.
            assert n>=counts[name] and width>=3,(name,key,n,width)
            result.append([src.relative_to(samples).as_posix(),duration,key,n,width,sha,*hashes])
        print(name,len(sets[0]),flush=True)
    table('Reference-Neuron/Recovery','project duration_s signal samples columns shared_sha256 old_console new_console',result)


if __name__=='__main__':
    compare(*(Path(x).resolve() for x in sys.argv[1:]))
