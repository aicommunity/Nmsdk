"""Step refinement of N05 projects with direct UNet coupling, one second per run."""
from itertools import combinations
import json
from pathlib import Path
import shutil
import sys
import numpy as np
from n05_saved import (root, samples, files, projects, cells, rows, reference, prepare,
                       exe, freq, digest, capture, table, check, decode)
from frame_results import signal, coincidence
from inertia import checksum

folder = 'Results/N05-Saved/Grid/'
out = root/folder
rates = (8000,16000,32000,64000)


def grid(project):
    return rates + ((128000,256000) if project in ('N05Return','N05Profile') else ())


def configure(d, hz):
    path = d/'project.ini'
    buf = path.read_bytes()
    for key in [b'DefaultTimeStep', b'GlobalTimeStep']:
        tag = b'<'+key+b'>8000<'
        check(buf.count(tag)==1, key)
        buf = buf.replace(tag, b'<'+key+b'>'+str(hz).encode()+b'<')
    mark = b'<MaxCalculationModelTime>'
    check(buf.count(mark)==1 and b'FractionalModelTime' not in buf, d)
    path.write_bytes(buf.replace(mark,b'<FractionalModelTime>1</FractionalModelTime>'+mark))


def inputs(raw, hz, ref):
    check(np.array_equal(raw['tick'][:,0],np.arange(hz)) and
          np.allclose(raw['clock'][:,0],np.arange(1,hz+1)/hz,rtol=0,atol=1e-10),hz)
    stimulus = signal(raw['tick'][:,0]/hz,raw['PGenerator.Output'][:,0])
    errors = []
    for a,b in zip(stimulus,ref['Two-output Pulse Generator']):
        check(len(a)==len(b),(hz,len(a),len(b)))
        errors.append(max(abs(a-b)))
    return errors


def collect(work, extend=False):
    out.mkdir(exist_ok=True,parents=True)
    records = []
    binary = digest(exe.read_bytes())
    if extend:
        records = [list(r.values()) for r in rows(folder+'Repeat.csv') if int(r['Hz']) in grid(r['project'])]
        check(len(records)==len({(r[0],r[1],r[2]) for r in records}) and {r[4] for r in records}=={binary},'base runs')
    for project,(series,_) in projects.items():
        ref = reference(series)
        src = samples/'ModelComparison'/project
        signature = digest(b''.join(bytes.fromhex(digest((src/f).read_bytes())) for f in files))
        with np.load(out.parent/(project+'.npz')) as file:
            original = dict(file)
        keys = [k.rsplit('.',1) for k in original if k not in ('tick','clock')]
        for hz in grid(project):
            if extend and sum(r[0]==project and int(r[1])==hz for r in records)==2:
                continue
            template = work/project/str(hz)/'template'
            batch = next(b for b in json.loads(freq.description.read_text())['batches'] if b['group']=='FF20')
            freq.prepare(template,batch,hz)
            path = out/f'{project}-{hz}.npz'
            for trial in (1,2):
                d = template.parent/str(trial)
                d.mkdir()
                for name in files:
                    shutil.copyfile(src/name,d/name)
                configure(d,hz)
                prepare(d,template,keys)
                raw = capture(exe,d,hz,in_memory=True)
                check(set(raw)==set(original),project)
                err = inputs(raw,hz,ref)
                if hz==8000:
                    check(all(np.array_equal(v,original[k]) for k,v in raw.items()), project)
                sha = checksum(raw)
                if trial==1:
                    np.savez_compressed(path,**raw)
                else:
                    with np.load(path) as old:
                        check(checksum(old)==sha, (project,hz))
                records.append([project,hz,trial,signature,binary,sha,*err])
                print(project,hz,trial,err,flush=True)
    table(folder+'Repeat','project Hz trial source_sha256 console_sha256 numeric_sha256 input_start_s input_end_s',records)


controls = {
    'N05Edges': [('Scale','016-B_T350_open_long-0'),('Precision','016-B_T350_open_long-0-tol9'),
                 ('Open35','016-B_T350_open_long-0-tol11')],
    'N05Return': [('', '016-B_50-0'),('N05','016-B_50_tol-0'),('N05','016-B_50_fine-0')],
    'N05Profile': [('Long','016-B_50_long-0'),('Precision','016-B_50_long-0-tol9')],
}


def references(project):
    previous = None
    mask = None
    for source,key in controls[project]:
        path = 'MATLAB/Direct/'+(source+'-' if source else '')+'Solver.csv'
        log = [r for r in rows(path) if r['series']==key]
        if source:
            check([r['repeat'] for r in log]==['1','2'],key)
            check(all(x['solver']=='ode45' for x in log),key)
            hashes = {x.get('mask_sha256') or x['masks_sha256'] for x in log}
            check(len(hashes)==1 and (mask is None or mask in hashes),key)
            mask, = hashes
            if source=='N05':
                check(all(x['same_masks']=='True' and x['baseline']==previous for x in log),key)
        else:
            check(len(log)==1 and log[0]['actual_solver']=='ode45',key)
        r = log[0]
        tol = float(r.get('rel_tol') or r.get('reltol') or r['post_reltol'])
        previous = key
        yield key,tol,reference(key)


def observe(project, raw, hz, cell):
    native = 'N'+cell+'.LTZone'
    result = {}
    for model, src, prop in [('PulseLib',native,'Output'),('NArticleNeuron',cell,'Signal')]:
        level = raw[src+'.'+prop]
        if project=='N05Return' and model=='PulseLib':
            result[model] = signal(raw['clock'][:,0],level[:,0])
        else:
            offset = raw[src+'.SwitchOffset']
            check(np.all(offset <= 1/hz),src)
            result[model] = decode(np.column_stack([level,offset]),hz)
    return result


def compare(x, y):
    values = []
    for a,b in zip(x,y):
        gap = (b[:min(len(a),len(b))]-a[:min(len(a),len(b))])*1000
        bad = np.flatnonzero(abs(gap)>.25)
        first = bad[0] if len(bad) else len(gap) if len(a)!=len(b) else None
        values += [len(a),len(b),coincidence(a,b),gap[0],max(abs(gap)) if len(a)==len(b) else None,
                   first+1 if first is not None else None]
    f,g = [1/np.mean(np.diff(v[0])) for v in (x,y)]
    spread = 100*(max(f,g)/min(f,g)-1)
    return values+[f,g,spread,spread<=1 and values[5] is None and values[11] is None]


def analyze():
    pairs, convergence, intervals, sensitivity, solvers = [],[],[],[],[]
    logs = rows(folder+'Repeat.csv')
    check(len(logs)==2*sum(len(grid(p)) for p in projects),'repeats')
    for project,(series,suffix) in projects.items():
        variants = list(references(project))
        check(variants[0][0]==series,project)
        ref = variants[0][2]
        for (k1,_,r1),(k2,_,r2) in zip(variants,variants[1:]):
            for cell,block in cells.items():
                solvers.append([project,cell,k1,k2,*compare(r1[block+suffix],r2[block+suffix])])
        source = samples/'ModelComparison'/project
        signature = digest(b''.join(bytes.fromhex(digest((source/f).read_bytes())) for f in files))
        previous = {}
        for hz in grid(project):
            with np.load(out/f'{project}-{hz}.npz') as path:
                raw = dict(path)
            for key,_,observed in variants:
                check(max(inputs(raw,hz,observed))<1e-10,(project,hz,key))
            records = [r for r in logs if r['project']==project and int(r['Hz'])==hz]
            check([r['trial'] for r in records]==['1','2'] and
                  {r['source_sha256'] for r in records}=={signature} and
                  {r['numeric_sha256'] for r in records}=={checksum(raw)},project)
            if hz==8000:
                with np.load(out.parent/(project+'.npz')) as orig:
                    check(checksum(orig)==checksum(raw),project)
            for cell,block in cells.items():
                trains = {'MATLAB':ref[block+suffix],**observe(project,raw,hz,cell)}
                for key,tol,observed in variants:
                    for name in ('PulseLib','NArticleNeuron'):
                        sensitivity.append([project,cell,hz,name,key,tol,
                                            *compare(observed[block+suffix],trains[name])])
                for left,right in combinations(trains,2):
                    pairs.append([project,series,cell,hz,left,right,*compare(trains[left],trains[right])])
                for name,(on,off) in trains.items():
                    key = cell,name
                    if name!='MATLAB' and key in previous:
                        old,z = previous[key]
                        convergence.append([project,cell,name,old,hz,*compare(z,(on,off))])
                    previous[key] = hz,(on,off)
                    if name=='MATLAB' and hz!=rates[0]:
                        continue
                    for j,t in enumerate(on):
                        intervals.append([project,cell,name,hz if name!='MATLAB' else None,j+1,
                                          1000*(t-.15),1000*(off[j]-.15) if j<len(off) else None,
                                          1000*(off[j]-t) if j<len(off) else None,
                                          1000*(t-on[j-1]) if j else None])
    fields = (' starts_left starts_right starts_paired delta_first_ms max_start_ms first_bad_start'
              ' ends_left ends_right ends_paired delta_end_ms max_end_ms first_bad_end'
              ' left_Hz right_Hz spread_pct pass_edges')
    return [('Comparison','project series cell Hz left right'+fields,pairs),
            ('Sensitivity','project cell Hz implementation series rel_tol'+fields,sensitivity),
            ('Solver','project cell first_series second_series'+fields,solvers),
            ('Convergence','project cell implementation coarse_Hz fine_Hz'+fields,convergence),
            ('Events','project cell implementation Hz index on_ms off_ms duration_ms interval_ms',intervals)]


if __name__ == '__main__':
    if len(sys.argv)>1:
        collect(Path(sys.argv[1]), '--extend' in sys.argv)
    for name,fields,data in analyze():
        table(folder+name,fields,data)
        print(name,len(data))
