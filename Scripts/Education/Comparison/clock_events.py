"""Clock controls with two real resets, including a non-integral delay in tick units."""
from pulse_events import project,run,exe,read,save,setp,os,execute,csv,table,Path,sys,hashlib
import math

def compare(base,old):
    # The previously measured five pulse sources must remain unchanged.
    for name in ('Final','FinalShort','FinalIzhShort'):
        run(base,name)
        for key in ('events.tsv','sizes.tsv','zone.tsv'):
            assert (base/name/key).read_bytes()==(old/name/key).read_bytes(),(name,key)
    print('Unchanged: 1410 event records and auxiliary tables',flush=True)
    records=[]
    for hz in [2000,8000,16000,32000]:
        for shift in [3.,3.25]:
            for kind in ['NPGenerator','NPulseGeneratorGrid']:
                d=base/f'{kind}-{hz}-{shift}'
                project(d,False,False)
                ini=d/'project.ini'
                ini.write_bytes(ini.read_bytes().replace(b'TimeStep>2000<',f'TimeStep>{hz}<'.encode()))
                for f in [d/'Model_00.xml',d/'Parameters_00.xml']:
                    m=read(f)
                    obj=m.find('Model/Components/Single')
                    obj.set('Class',kind)
                    setp(obj,Frequency=hz/8,PulseLength=1/hz,Delay=shift/hz,AvgInterval=.1)
                    save(f,m)
                dest=d/'events.tsv'
                execute(exe,d,[],d/'events.log',dict(os.environ,NMSDK_EDUCATION_PROBE=str(dest),
                    NMSDK_EDUCATION_HZ=str(hz),NMSDK_EDUCATION_EVENTS='1'))
                with dest.open() as f:
                    data={r['stage']:r for r in csv.DictReader(f,delimiter='\t') if r['component']=='Single'}
                assert len(data)==94
                for stage in ['opened','0_reset','1_reset','disabled']:
                    assert data[stage]['count_and_times_s']=='0' and float(data[stage]['level'])==0.
                for rep in [0,1]:
                    seen=[]
                    for tick in range(45):
                        row=data[f'{rep}_{tick}']
                        if float(row['level'])>0:seen.append(tick)
                        n,*times=row['count_and_times_s'].split()
                        assert int(n)==len(times)==len(seen)
                        expected=[t/hz if kind=='NPulseGeneratorGrid' else t*(1000000//hz)/1e6 for t in seen]
                        assert all(abs(float(a)-b)<1.e-15 for a,b in zip(times,expected)),(kind,hz,rep,row,expected)
                    first=math.ceil(shift) if kind=='NPulseGeneratorGrid' else math.ceil((shift/hz)*1e6/(1000000//hz))
                    assert seen==list(range(first,45,8)),(kind,hz,shift,seen,first)
                    records.append([kind,hz,shift,rep+1,len(seen),seen[0],math.ceil(shift),times[0],times[-1],
                                    max(abs(float(a)-b/hz) for a,b in zip(times,seen)),hashlib.sha256(dest.read_bytes()).hexdigest()])
                print(kind,hz,shift,seen,flush=True)
    table('Results/N01-Nonlinear/GeneratorGrid/Events','generator Hz delay_ticks reset pulses first_tick expected_grid_tick first_time_s last_time_s max_clock_error_s trace_sha256',records)

if __name__=='__main__':compare(*(Path(p).resolve() for p in sys.argv[1:]))
