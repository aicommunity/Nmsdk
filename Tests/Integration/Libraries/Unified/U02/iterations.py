"""Independent check of all recorded Iris 51 training iterations on the Iris node."""
from pathlib import Path
import csv
import json
import hashlib
import sys
import tarfile
import io

assert sys.platform=='linux' and not sys.flags.optimize
base = Path.cwd()
sys.path.insert(0,str(base/'work'))
import classic
out = base/'summary'/sys.argv[1]
out.mkdir()
archive = base/'work'/'observations.tar.gz'
report = dict(observations=hashlib.sha256(archive.read_bytes()).hexdigest(),modes=[])
examples = []
with tarfile.open(archive,mode='r:gz') as f:
    for mode in range(3):
        data = f.extractfile('mode%02d/trace.csv'%mode)
        rows = csv.DictReader(io.TextIOWrapper(data))
        g = classic.learn(classic.X[50],rule='mixed',order=min(mode,1),digits=4 if mode==2 else None)
        assert len(g)==[25,22,22][mode]
        events = [[] for _ in range(5)]
        previous = [0]*5
        mismatches = []
        checks = [0]*3
        count = 0
        length = 0
        for i,row in enumerate(rows):
            step,j = divmod(i,5)
            assert int(row['line'])==j+1 and int(row['step'])==step
            assert int(row['usec'])==(step+1)*500
            level = int(row['level'])
            assert level in (0,1)
            n_contacts = int(row['contacts'])
            if level or 360<=step%1333<=630:
                assert n_contacts==int(row['S']) and n_contacts>0
                checks[0] += n_contacts
                checks[1] += int(row['port_errors'])
                checks[2] += int(row['read_errors'])
            if level and not previous[j]:
                k = len(events[j])
                d,s = int(row['D']),int(row['S'])
                events[j].append(step)
                expected = [500,400,451,417,601][j] + k*1333
                examples.append(dict(mode=mode,trial=k+1,line=j+1,step=step,expected=expected,
                                     d=d,s=s,expected_d=g[k]['D'][j],expected_s=g[k]['S'][j]))
                if step!=expected or (d,s)!=(g[k]['D'][j],g[k]['S'][j]):
                    mismatches.append(examples[-1])
                count += 1
            if level:
                length += 1
            if not level and previous[j]:
                assert step-events[j][-1]==2
            previous[j]=level
        assert j==4 and not any(previous) and all(len(e)==len(g) for e in events)
        assert length==2*count
        report['modes'].append(dict(mode=mode,presentations=len(g),edges=count,reads=checks[0],
                                    port_errors=checks[1],read_errors=checks[2],mismatches=len(mismatches),
                                    steps=step+1))
with (out/'events.csv').open('x',newline='') as f:
    w = csv.DictWriter(f,fieldnames=list(examples[0]))
    w.writeheader()
    w.writerows(examples)
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
print(report)
assert all(m['port_errors']==m['read_errors']==m['mismatches']==0 for m in report['modes'])
