"""Check effective settings and describe the earlier experiments without fitting them."""
from matlab_results import Run,events,interval,discover,digest,dest
from campaign import table,csv,np,sys,Path,root
import re,gzip,io,json,hashlib

def readrows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.reader(f))

def writecompressed(name,columns,rows):
    stream=io.StringIO(newline='')
    writer=csv.writer(stream,lineterminator='\n')
    writer.writerow(columns.split())
    writer.writerows(rows)
    (dest/(name+'.csv.gz')).write_bytes(gzip.compress(stream.getvalue().encode('utf-8-sig'),mtime=0))

def describe(run,summary,levels):
    for p in run.ports:
        path=run.folders[0]/(p['key']+'.csv')
        if not path.exists():continue
        trace=np.loadtxt(path,delimiter=',',ndmin=2)
        assert np.isfinite(trace).all() and (np.diff(trace[:,0])>=0).all(),path
        t=trace[:,0]
        block=p['block'].partition('/')[2].strip()
        for col,x in enumerate(trace[:,1:].T,1):
            ident=[run.key,p['key'],block,p['port'],col]
            summary.append(ident+[len(t),t[0],t[-1],x[0],x[-1],x.min(),x.max(),t[np.argmax(x)]])
            if '/' in block or trace.shape[1]!=2:continue
            if re.search(r'Mux|ounter|^C\d|Gain|Sum',block):continue
            if not np.all(np.isin(x,[0,1,2,100])) or max(x)==0:continue
            front=events(t,x)
            off=events(t,-x,-.5)
            if len(off) and off[0]==0:off=off[1:]
            assert len(front) in [len(off),len(off)+1]
            durations=1000*(off-front[:len(off)])
            levels.append(ident+[x.max(),int(x[0]>.5),len(front),len(durations),
                np.mean(durations) if len(durations) else None,interval(front),
                ';'.join('%.11g'%q for q in front),';'.join('%.11g'%q for q in durations)])
def main(paths):
    summary=[];levels=[];settings=[];masks=[];treatment=[];seen=set()
    # Preliminary runs can have the same model name but different port IDs.
    # Require every published trace to belong to the selected final run.
    with (dest/'Signal-Repeat.csv').open(encoding='utf-8-sig',newline='') as f:
        manifest=list(csv.DictReader(f))
    expected={(q['series'],q['signal']):q['first_sha256'] for q in manifest}
    assert len(expected)==len(manifest) and all(q['identical']=='True' for q in manifest)
    for p in (dest/'Signals').rglob('*.csv.gz'):
        actual=hashlib.sha256(gzip.decompress(p.read_bytes())).hexdigest()
        assert actual==expected.get((p.parent.name,p.name.split('.')[0])),p
    for path in sorted(paths,key=lambda p:p.name=='primary1'):
        for r in discover(path):
            if r.key in seen:continue
            seen.add(r.key)
            if r.mode=='A' and 'Msk' not in r.model:describe(r,summary,levels)
            for k,output in [('masks',masks),('treatment',treatment),('settings',settings)]:
                data=[readrows(d/(k+'.csv'))[1:] for d in r.folders]
                if k=='settings':
                    a,b=[q[0] for q in data]
                    assert a[:3]+a[4:]==b[:3]+b[4:] and a[3]=='1' and b[3]=='2'
                    assert int(a[2])==r.hz and a[1]==r.mode
                    # get_param in the post-simulation callback can already
                    # report the restored configuration. Use the run metadata.
                    meta=json.loads(a[7])
                    if r.hz:assert meta['Solver']=='ode4' and abs(float(meta['FixedStepSize'])-1/r.hz)<1.e-14
                    settings.append([r.key,*a[:3],meta['Solver'],meta.get('FixedStepSize',''),*a[4:]])
                    continue
                assert data[0]==data[1],(r.key,k)
                assert all(len(row)==(4 if k=='masks' else 3) for row in data[0]),(r.key,k)
                output.extend([[r.key,*row] for row in data[0]])
    table('MATLAB/Direct/Solver','series MATLAB mode fixed_Hz actual_solver actual_step_s post_solver post_step post_reltol metadata',settings)
    table('MATLAB/Direct/Changes','series block property setting',treatment)
    writecompressed('Applied-masks','series block parameter expression value',masks)
    table('MATLAB/Direct/Signal-Statistics','series signal block port column samples start_s end_s initial final minimum maximum peak_at_s',summary)
    table('MATLAB/Direct/Levels','series signal block port column maximum starts_high high_intervals complete_intervals average_duration_ms mean_ISI_Hz starts_s durations_ms',levels)
    print(len(settings),'series',len(masks),'mask values',len(treatment),'treatments',len(summary),'numeric channels',len(levels),'levels')
if __name__=='__main__':main([Path(v) for v in sys.argv[1:]])
