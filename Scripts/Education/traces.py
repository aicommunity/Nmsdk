"""Export one copy of each identical pair of measured traces."""
from pathlib import Path
import csv,sys
from run import signal
from projects import groups
root=Path(sys.argv[1])
with open(sys.argv[2],'w',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(['group','cell','step_us','interval_start_ms','input','end_mV','spike','spike_time_ms'])
    for hz in (2000,4000,8000):
        for group,cases in groups.items():
            first=root/f'{hz}-1'/group
            second=root/f'{hz}-2'/group
            pulse=signal(first,'PGenerator')
            for name,*_ in cases:
                rows=signal(first,name)
                assert rows==signal(second,name)
                assert len(rows)==len(pulse)==(hz*2//5 if group=='Fig5' else hz//5)
                for r,x in zip(rows,pulse):
                    assert r[:2]==x[:2]
                    writer.writerow([group,name,1000000//hz,round(r[1]*1000,6),int(x[2]),r[2]*1000,
                                     int(r[3]),(r[1]+r[4])*1000 if r[3] else ''])
