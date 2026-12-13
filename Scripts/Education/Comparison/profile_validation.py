"""Replay old projects after registration, verify profile saves and compare frequency grids."""
from native_profile import (configure,read_rows,Path,sys,digest,checksum,table,np,folder,report,target,
                            cells,decode,sample,assess,stats,exe,check_input,settings,source)
from native_edges import prepare_case,capture,late,read
from forced_reload import replay
from native import execute
import shutil


def controls(base,prod):
    hz=32000
    plan=settings(hz)
    checks=[]
    for mode,name in [('both','middle-direct'),('mean','mean-direct')]:
        path,expected=source(hz,name)
        d=base/name
        prepare_case(d,plan,hz,mode)
        raw=capture(exe,d,hz,in_memory=True)
        with np.load(path) as a:
            assert len(a)==len(raw)==29 and all(np.array_equal(a[k],raw[k]) for k in a)
        assert checksum(raw)==expected
        checks.append([name,len(raw),expected,digest(exe)])
    table(report+'/Previous','variant arrays unchanged_sha256 exe_sha256',checks)
    d=base/'32000/full-loop/repeat'
    r=read_rows(target/'32000-full-loop/Runs.csv')[-1]
    assert r['step']=='repeat' and r['changed']=='0'
    replay(d,base/'reload',prod,r,report,hz,['ReturnLevel','ReturnTimes'])

def direct(base,prod):
    hz=8000
    d=base/'direct'
    plan=settings(hz)
    prepare_case(d,plan,hz,'mean')
    doc=read(d/'Model_00.xml')
    configure(doc.find('Model/Components'),'full')
    late.midpoint.store_pair(doc,d)
    checks=[]
    for i in range(4):
        if i:execute(prod,d,['-s','-t','0.001','-S','-x'],base/f'save{i}.log')
        folder=base/f'live{i}'
        folder.mkdir()
        for f in ['project.ini','Model_00.xml','Parameters_00.xml','Interface.xml']:shutil.copyfile(d/f,folder/f)
        q=capture(exe,folder,hz,in_memory=True)
        assert len(q)==29 and check_input(q,plan,hz)==43
        if not i:first=checksum(q)
        else:assert checksum(q)==first
        np.savez_compressed(folder/'states.npz',**q)
        counts=[len(decode(sample(q,k),hz)[0]) for k in cells]
        assert min(counts)>0
        checks.append([i,hz,*counts,first,digest(folder/'trace.tsv'),digest(exe),digest(prod)])
    table(report+'/Direct','save Hz motor renshaw arrays_sha256 trace_sha256 observer_sha256 production_sha256',checks)

def compare(base):
    data={};summary=[];grid=[]
    for sub in sorted(target.glob('*-*')):
        if not sub.is_dir() or not (sub/'Runs.csv').is_file():continue
        hz,mode=sub.name.split('-',1)
        hz=int(hz)
        rows=read_rows(sub/'Runs.csv')
        assert rows[-1]['step']=='repeat' and rows[-2]['arrays_sha256']==rows[-1]['arrays_sha256']
        link=mode.endswith('loop')
        if link:
            assert rows[-1]['changed']==rows[-2]['changed']=='0'
            assert all(a['output_sha256']==b['input_sha256'] for a,b in zip(rows,rows[1:]))
        with np.load(base/str(hz)/mode/'repeat/states.npz') as q:
            assert checksum(q)==rows[-1]['arrays_sha256']
            for k in cells:data[hz,mode,k]=decode(sample(q,k),hz)[0]
        for r in read_rows(sub/'Comparison.csv'):
            summary.append([hz,mode,r['batch'],r['cell'],len(rows)-1,*[r[f] for f in stats.split()],
                            r['ends1'],r['ends2'],r['paired_ends'],r['max_ends_ms']])
    for key in cells:
        for a,b in [(8000,16000),(16000,32000)]:
            grid.append([key,a,b,*assess(data[a,'full-loop',key],data[b,'full-loop',key],.15,1.)])
    table(report+'/Comparison','Hz mode batch cell passes '+stats+' ends1 ends2 paired_ends max_ends_ms',summary)
    table(report+'/Convergence','cell coarse finer '+stats,grid)
    print(len(summary),'comparisons',len(grid),'grid pairs')

if __name__=='__main__':
    dest=Path(sys.argv[1]).resolve()
    if len(sys.argv)>2:
        production=Path(sys.argv[2]).resolve()
        direct(dest,production)
        controls(dest,production)
        for log in dest.rglob('*.log'):
            assert not any(line.startswith(b'E') for line in log.read_bytes().splitlines()),log
    else:compare(dest)
