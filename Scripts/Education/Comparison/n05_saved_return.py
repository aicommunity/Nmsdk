"""Vary only the return synapse coefficient in the two N05Profile circuits."""
import sys
import json
from itertools import combinations
from pathlib import Path
import numpy as np
from n05_saved_grid import (folder, out, rows, table, check, samples, files, prepare, freq, exe,
                            digest, checksum, capture, configure, inputs, reference, observe,
                            cells, compare, shutil, grid)

series = '016-B_50_fine-0'
project = 'N05Profile'
rates = grid(project)
directory = out/'Return'
location = folder+'Return/'


def change(d):
    from native import read, save
    for name in ['Model_00.xml','Parameters_00.xml']:
        doc = read(d/name)
        model = doc.find('Model/Components')
        native = model.find('NMotor/Components/Dendrite1_3/Components/InhSynapse1/Parameters/InhibitionCoeff')
        article = model.find('Motor/Parameters/MaskInhibitionCoefficients')
        check(native.text=='2.0' and article.text=='0.2 2.0',name)
        native.text='1.0'
        article.text='0.2 1.0'
        save(d/name,doc)


def run(work,extend=False):
    directory.mkdir(exist_ok=True,parents=True)
    records = [list(r.values()) for r in rows(location+'Repeat.csv')] if extend else []
    src = samples/'ModelComparison'/project
    binary = digest(exe.read_bytes())
    original = rows(folder+'Repeat.csv')
    keys = [k.rsplit('.',1) for k in npz_keys() if k not in ('tick','clock')]
    ref = reference(series)
    for hz in rates:
        if extend and sum(int(r[0])==hz for r in records)==2:
            continue
        template = work/str(hz)/'template'
        batch = next(b for b in json.loads(freq.description.read_text())['batches'] if b['group']=='FF20')
        freq.prepare(template,batch,hz)
        for trial in (1,2):
            d = template.parent/str(trial)
            d.mkdir()
            for name in files:
                shutil.copyfile(src/name,d/name)
            prior, = [r for r in original if r['project']==project and int(r['Hz'])==hz and int(r['trial'])==trial]
            check(digest(b''.join(bytes.fromhex(digest((d/f).read_bytes())) for f in files))==prior['source_sha256']
                  and binary==prior['console_sha256'],project)
            change(d)
            configure(d,hz)
            prepare(d,template,keys)
            data = capture(exe,d,hz,in_memory=True)
            check(max(inputs(data,hz,ref))<1e-10,hz)
            path = directory/f'K1-{hz}.npz'
            sha = checksum(data)
            if trial==1:
                np.savez_compressed(path,**data)
            else:
                with np.load(path) as old:
                    check(checksum(old)==sha,hz)
            records.append([hz,trial,sha,binary,digest((d/'Model_00.xml').read_bytes()),
                            digest((d/'Parameters_00.xml').read_bytes())])
            print(hz,trial,flush=True)
    table(location+'Repeat','Hz trial numeric_sha256 console_sha256 model_sha256 parameters_sha256',records)


def verify_pair(baseline, changed):
    """Compare the two instrumented projects including the time configuration."""
    from tempfile import TemporaryDirectory
    from native import read
    from lxml import etree
    check((baseline/'project.ini').read_bytes()==(changed/'project.ini').read_bytes(),changed)
    with TemporaryDirectory(dir=changed.parent) as tmp:
        names = ('Model_00.xml','Parameters_00.xml')
        for name in names:
            shutil.copyfile(baseline/name,Path(tmp)/name)
        change(Path(tmp))
        for name in names:
            check(etree.tostring(read(Path(tmp)/name))==etree.tostring(read(changed/name)),changed/name)


def npz_keys():
    with np.load(out.parent/(project+'.npz')) as file:
        return list(file)


def analyze():
    records = rows(location+'Repeat.csv')
    original = rows(folder+'Repeat.csv')
    ref = reference(series)
    results, response = [], []
    for hz in rates:
        reports = [r for r in records if int(r['Hz'])==hz]
        check([r['trial'] for r in reports]==['1','2'] and
              all(reports[0][k]==reports[1][k] for k in reports[0] if k!='trial'),hz)
        by_cell = {}
        for k, path in [(1,directory/f'K1-{hz}.npz'),(2,out/f'{project}-{hz}.npz')]:
            with np.load(path) as data:
                raw = dict(data)
            log = reports if k==1 else [r for r in original if r['project']==project and int(r['Hz'])==hz]
            check([r['numeric_sha256'] for r in log]==[checksum(raw)]*2,hz)
            check(max(inputs(raw,hz,ref))<1e-10,hz)
            for cell,block in cells.items():
                trains = {'MATLAB':ref[block+('1' if k==1 else '')],**observe(project,raw,hz,cell)}
                by_cell[cell,k] = trains
                for left,right in combinations(trains,2):
                    results.append([hz,k,cell,left,right,*compare(trains[left],trains[right])])
        for cell in cells:
            for name in by_cell[cell,1]:
                a,b = [by_cell[cell,k][name][0] for k in (1,2)]
                response.append([hz,cell,name,len(a),len(b),len(b)-len(a),1000*(b[0]-a[0])])
    suffix = ' '.join(list(rows(folder+'Comparison.csv')[0])[6:])
    table(location+'Comparison','Hz coefficient cell left right '+suffix,results)
    table(location+'Response','Hz cell implementation count_K1 count_K2 increase delta_first_ms',response)


if __name__ == '__main__':
    if len(sys.argv)==4 and sys.argv[1]=='--verify':
        for hz in rates:
            for trial in ('1','2'):
                verify_pair(Path(sys.argv[2])/project/str(hz)/trial, Path(sys.argv[3])/str(hz)/trial)
    elif len(sys.argv)>1:
        run(Path(sys.argv[1]),'--extend' in sys.argv)
    analyze()
