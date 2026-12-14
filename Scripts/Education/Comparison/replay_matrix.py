"""Rerun the saved S4 protocol without rewriting the original series."""
from midpoint import (batches, capture, csv, digest, exe, hashlib, np, out, Path,
                      prepare, protocol, sys, table, trace)


def replay(base):
    with (out/'Repeat.csv').open(encoding='utf-8-sig') as f:
        control={(r['group'],r['case'],int(r['Hz']),int(r['trial'])):r['sha256_numeric']
                 for r in csv.DictReader(f) if r['stage']=='4'}
    version=digest(exe)
    rows=[]
    for stage,hz in protocol['runs']:
        if stage!=4:continue
        for b in batches:
            group=b['group']
            steps=round(hz*b['stop_s'])
            for trial in [1,2]:
                d=base/group/f'{hz}-{trial}'
                marker=d/'replay.sha256'
                if not marker.exists():
                    if d.exists():raise RuntimeError(d)
                    prepare(d,b,hz,stage)
                    capture(exe,d,steps)
                    marker.write_text(version)
                assert marker.read_text()==version
                for c in b['cases']:
                    uid=c['id']
                    key=(group,uid,hz,trial)
                    x=trace(d,c,hz,stage)
                    y=np.loadtxt(out/f'S4/{group}-{uid}-{hz}.csv.gz',delimiter=',',skiprows=1)
                    assert x.shape==y.shape==(steps,10)
                    assert hashlib.sha256(y.tobytes()).hexdigest()==control[key]
                    actual=hashlib.sha256(x.tobytes()).hexdigest()
                    if actual!=control[key]:
                        raise ValueError((key,np.max(abs(x-y),axis=0)))
                    rows.append([*key,steps,control[key],actual,version])
            print(group,hz,flush=True)
    assert len(rows)==len(control)==360 and {tuple(r[:4]) for r in rows}==set(control)
    table('Results/Midpoint/Replay2022',
          'group cell Hz trial samples archive_sha256 current_sha256 console_sha256',rows)


if __name__=='__main__':
    replay(Path(sys.argv[1]).resolve())
