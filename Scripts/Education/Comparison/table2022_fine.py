"""Refine only the five C3 waveform discrepancies identified at 32 kHz."""
from table2022_results import *

out=dest/'Refinement'
target=result+'/Refinement'
rates=(64000,128000)

def subset():
    selected={(r['group'],r['case']) for r in rows(dest/'Gaps.csv')
              if r['profile']=='C3' and r['Hz']=='32000' and int(r['excess_samples'])}
    assert len(selected)==5
    for b in batches:
        items=[c for c in b['cases'] if (b['group'],c['id']) in selected]
        if items:yield dict(b,cases=items,profiles=['C3'])

def collect(exe,work):
    out.mkdir(exist_ok=True)
    records=[]
    version=hashlib.sha256(exe.read_bytes()).hexdigest()
    assert {r['exe_sha256'] for r in rows(dest/'CppRuns.csv')}=={version}
    for hz in rates:
        for b in subset():
            group=b['group']
            name=f'{group}-{hz}'
            for trial in [1,2]:
                d=work/name/str(trial)
                marker=d/'done.json'
                if marker.exists():
                    row=json.loads(marker.read_text())
                    assert row[:4]==[group,hz,trial,version]
                else:
                    a=record(d,b,hz,exe)
                    row=[group,hz,trial,version,digest(a),len(a),len(a['clock'])]
                    if trial==1:np.savez_compressed(out/(name+'.npz'),**a)
                    marker.write_text(json.dumps(row))
                if trial==1:first=row
                else:assert first[3:]==row[3:]
                records.append(row)
                print(name,trial,flush=True)
            table(target+'/Runs','group Hz trial exe_sha256 sha256 signals samples',records)

if __name__=='__main__':collect(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
