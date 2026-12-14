"""Replay the three saved N05 projects. Only copies receive an additional recorder."""
import csv
import gzip
import io
from pathlib import Path
import sys
import shutil
import json
import numpy as np
from wiring_replay import prepare, freq, exe, digest, capture, root, samples, table
from native_forced import decode
from model_selection import check

folder = 'Results/N05-Saved/'
out = root / folder
projects = {'N05Edges': ('016-B_T350_open_long-0', ''),
            'N05Return': ('016-B_50-0', '1'),
            'N05Profile': ('016-B_50_long-0', '')}
cells = {'Motor': 'Size3 Cell', 'Renshaw': 'Simple Cell'}
files = ['Model_00.xml','Parameters_00.xml','Interface.xml','README.md','project.ini']


def rows(path):
    with (root/path).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def replay(work):
    template = work/'template'
    batch = next(b for b in json.loads(freq.description.read_text())['batches'] if b['group']=='FF20')
    freq.prepare(template, batch, 8000)
    out.mkdir(exist_ok=True, parents=True)
    records = []
    for project in projects:
        src = samples/'ModelComparison'/project
        signature = digest(b''.join(bytes.fromhex(digest((src/f).read_bytes())) for f in files))
        prior = {r['key']:r for r in rows('Results/Wiring-Replay.csv')
                 if r['project']==project and r['cycle']=='0'}
        check(len(prior)==5 and {r['source_sha256'] for r in prior.values()}=={signature}, project)
        keys = [k.rsplit('.',1) for k in prior]
        for c in cells:
            keys.append((c, 'SwitchOffset'))
            if project != 'N05Return':
                keys.append(('N'+c+'.LTZone','SwitchOffset'))
        for trial in [1,2]:
            d = work/project/str(trial)
            d.mkdir(parents=True)
            for name in files:
                shutil.copyfile(src/name,d/name)
            prepare(d,template,keys)
            data = capture(exe,d,8000,in_memory=True)
            for k, r in prior.items():
                check(digest(data[k].tobytes())==r['current_sha256'], (project,k))
            for k in sorted(data):
                records.append([project,trial,k,data[k].size,digest(data[k].tobytes()),signature,digest(exe.read_bytes())])
            path = out/(project+'.npz')
            if trial==1:
                np.savez_compressed(path,**data)
            else:
                with np.load(path) as old:
                    check(set(old)==set(data) and all(np.array_equal(old[k],v) for k,v in data.items()),project)
            print(project, trial, flush=True)
    table(folder+'Repeat','project trial signal values sha256 source_sha256 console_sha256',records)


def reference(series):
    from frame_results import signal
    direct = 'MATLAB/Direct/'
    record, = [r for index in ['Archive-Index.csv','Archive-Supplement.csv']
               for r in rows(direct+index) if r['series']==series]
    keys = {x['signal']:x for x in rows(direct+record['ledger']) if x['series']==series}
    result = {}
    # Both Size3 blocks connect to output 1. Generator output 2 only feeds Scope1.
    for port in rows(direct+'Ports/016/ports.csv'):
        if port['port'] != '1':
            continue
        key = port['key']
        raw = gzip.decompress((root/direct/'Signals'/series/(key+'.csv.gz')).read_bytes())
        check(digest(raw)==keys[key]['first_sha256']==keys[key]['second_sha256'],key)
        t, y = np.loadtxt(io.BytesIO(raw), delimiter=',').T
        check(t[0]==0 and t[-1]>=1 and np.all(np.diff(t)>=0),key)
        result[port['block'].partition('/')[2]] = tuple(x[x<1] for x in signal(t,y))
    return result


def compare():
    from frame_results import signal, coincidence
    from itertools import combinations
    results, details, cross = [], [], []
    log = rows(folder+'Repeat.csv')
    for project,(series,suffix) in projects.items():
        ref = reference(series)
        with np.load(out/(project+'.npz')) as file:
            raw = dict(file)
        prior = {r['key']:r for r in rows('Results/Wiring-Replay.csv')
                 if r['project']==project and r['cycle']=='0'}
        src = samples/'ModelComparison'/project
        signature = digest(b''.join(bytes.fromhex(digest((src/f).read_bytes())) for f in files))
        check(len(prior)==5 and all(digest(raw[k].tobytes())==r['current_sha256']
                                    and signature==r['source_sha256'] for k,r in prior.items()),project)
        for k,v in raw.items():
            records = [r for r in log if (r['project'],r['signal'])==(project,k)]
            check([x['trial'] for x in records]==['1','2'] and
                  {x['sha256'] for x in records}=={digest(v.tobytes())} and
                  {x['source_sha256'] for x in records}=={signature},k)
        check(np.array_equal(raw['tick'][:,0],np.arange(8000)) and
              np.allclose(raw['clock'][:,0],np.arange(1,8001)/8000,atol=1e-10,rtol=0),project)
        stimulus = signal(raw['tick'][:,0]/8000,raw['PGenerator.Output'][:,0])
        for a,b in zip(stimulus,ref['Two-output Pulse Generator']):
            check(len(a)==len(b) and max(abs(a-b))<1e-10,project)
        start = stimulus[0][0]
        for cell, block in cells.items():
            name = 'N'+cell+'.LTZone'
            trains = {'MATLAB':ref[block+suffix]}
            for impl,key,value in [('PulseLib',name,'Output'),('NArticleNeuron',cell,'Signal')]:
                level = raw[key+'.'+value]
                if key+'.SwitchOffset' in raw:
                    offset = raw[key+'.SwitchOffset']
                    check(np.all(offset<=1/8000),key)
                    trains[impl] = decode(np.column_stack([level,offset]),8000)
                else:
                    check(project=='N05Return' and impl=='PulseLib',project)
                    trains[impl] = signal(raw['clock'][:,0],level[:,0])
            for impl,(on,off) in trains.items():
                check(len(off)<=len(on)<=len(off)+1 and min(on)>start,cell)
                for j,t in enumerate(on):
                    details.append([project,cell,impl,j+1,1000*(t-start),
                                    1000*(off[j]-start) if j<len(off) else None,
                                    1000*(off[j]-t) if j<len(off) else None,
                                    1000*(t-on[j-1]) if j else None])
            for left,right in combinations(trains,2):
                x,y = trains[left],trains[right]
                row = [project,series,cell,left,right]
                for a,b in zip(x,y):
                    row.extend([len(a),len(b),coincidence(a,b),1000*(b[0]-a[0]),
                                1000*max(abs(a-b)) if len(a)==len(b) else None])
                f,g = [1/np.mean(np.diff(v[0])) for v in (x,y)]
                widths = [1000*np.mean(off-on[:len(off)]) for on,off in (x,y)]
                results.append(row+[f,g,100*(g/f-1),*widths])
                if left=='MATLAB' and project!='N05Profile':
                    old, = [r for r in rows('Model-History/N05-Projects.csv') if
                            (r['project'],r['cell'],r['implementation'])==(project,cell,right)]
                    for key,v in zip(['matlab_count','cpp_count','paired_025ms','delta_first_ms',
                                      'max_indexed_ms','frequency_error_pct'],row[5:10]+[100*(g/f-1)]):
                        before = float(old[key]) if old[key] else None
                        diff = v-before if before is not None and v is not None else None
                        check((v is None)==(before is None) and (diff is None or abs(diff)<1e-6),
                              (project,cell,right,key,before,v))
                        cross.append([project,cell,right,key,before,v,diff])
    table(folder+'Events','project cell implementation index on_ms off_ms duration_ms interval_ms',details)
    table(folder+'Comparison','project series cell left right starts_left starts_right starts_paired delta_first_ms max_start_ms ends_left ends_right ends_paired delta_first_end_ms max_end_ms left_Hz right_Hz error_pct width_left_ms width_right_ms',results)
    table(folder+'Historical-Control','project cell implementation metric previous direct difference',cross)
    print(len(details),len(results),len(cross))
    check(len(cross)==48 and len(results)==18, 'incomplete project coverage')


if __name__ == '__main__':
    if len(sys.argv)>1:
        replay(Path(sys.argv[1]))
    compare()
