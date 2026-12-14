"""Pair archived potentials on both original grids. No phase fitting or event exclusion."""
import gzip, hashlib, io, json
from pathlib import Path
import numpy as np
from model_selection import anchors, read, unique, check, root, table
from matlab_results import events
from inertia import checksum
from pacemaker_results import relay_events

direct='MATLAB/Direct/'
dest='Results/LinkedCurves/'
limit=.0005

def signal(r,port):
    series=r['series']
    code,mode,_=series.split('-')
    entry=unique([x for x in read(direct+'Ports/'+code+'/ports')
                  if x['block']==r['matlab_cell'] and int(x['port'])==port])
    key=entry['key']
    path=root/direct/'Signals'/series/(key+'.csv.gz')
    if mode.startswith('Reset_'):
        row=unique([x for x in read('Results/Multistate/Signals') if x['mode']==mode and
                    x['block']==entry['block'] and int(x['port'])==port])
        check(row['file']==key+'.csv',row)
        sha=row['sha256_both']
        if not path.exists():
            folder=Path('.lab/mw/ms03reset')/code
            raw=[(folder/f'{mode}_0_{i}'/row['file']).read_bytes() for i in [1,2]]
            check(raw[0]==raw[1] and hashlib.sha256(raw[0]).hexdigest()==sha,row)
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(gzip.compress(raw[0],mtime=0))
    else:
        row=unique([x for x in read(direct+'Special-Repeat') if x['series']==series and x['signal']==key])
        sha=row['first_sha256']
        check(sha==row['second_sha256'],row)
    data=gzip.decompress(path.read_bytes())
    check(hashlib.sha256(data).hexdigest()==sha,path)
    t,y=np.loadtxt(io.BytesIO(data),delimiter=',',ndmin=2).T
    check(np.all(np.diff(t)>=0) and np.isfinite([t,y]).all() and t[0]==0,path)
    return t,y

def metrics(t,x,u,y):
    # Evaluate each original sample, including both sides of simultaneous samples.
    check(t[0]==u[0]==0 and t[-1]==u[-1] and x[0]==y[0]==0,'time span or initial value')
    a=abs(x-np.interp(t,u,y))
    b=abs(y-np.interp(u,t,x))
    err=np.r_[a,b]
    times=np.r_[t,u]
    ix=err.argmax()
    bad=times[err>limit]
    return [err[ix],1000*times[ix],1000*bad.min() if bad.size else None,
            np.sqrt(np.mean(b*b)),x.max()-y.max(),1000*t[x.argmax()],1000*u[y.argmax()],a.max(),b.max()]

def validate_inputs(r,d,hz,multi):
    src=dict(r,matlab_cell=r['matlab_cell'].split('/')[0]+'/Two-output Pulse Generator')
    for p,k in enumerate(['input','second'] if multi else ['input'],1):
        t,v=signal(src,p)
        check(v[0]==v[-1]==0 and set(np.unique(v))<={0,1},src)
        a,b=t[1:][np.diff(v)>0],t[1:][np.diff(v)<0]
        check(a.shape==b.shape and np.all(b>=a),src)
        mask=b-a>1e-12
        if not mask.all():
            check(r['group']=='Electric' and np.allclose(a[~mask],[.8],atol=1e-12,rtol=0),src)
        y=np.zeros_like(d[k])
        for start,end in zip(a[mask],b[mask]):
            check(abs(start*hz-round(start*hz))<1e-7 and abs(end-start-.001)<1e-12,src)
            y[round(start*hz):round(end*hz)]=1
        check(np.array_equal(y,d[k]),(src,hz,k))

def boundary():
    rows=[]
    for hz in [64000,128000]:
        with np.load(root/f'Results/Oscillation/Pairs-LongA-{hz}.npz') as a, \
             np.load(root/f'Results/Oscillation/Pairs-LongB-{hz}.npz') as b:
            for j in [0,1]:
                check(np.array_equal(b['ref_inputs'][:,j],a['ref_level']),hz)
            for cell,d in [('LongA',a),('LongB',b)]:
                t=d['end_s']
                diff=np.flatnonzero(d['level']!=d['ref_level'])
                start=t[diff[0]] if diff.size else None
                x,y=relay_events(d,hz)
                check(len(x)==len(y),(cell,hz))
                for i,(l,r) in enumerate(zip(x,y),1):
                    edge=round(l*hz)/hz
                    rows.append([hz,cell,i,1000*l,1000*r,(l-r)*1e9,1000*edge,
                                 (l-edge)*1e9,(r-edge)*1e9,np.ceil(l*hz)!=np.ceil(r*hz),
                                 1000*start if start is not None else None])
    return rows

def generate():
    detail=[];summary=[]
    for r in anchors():
        g,c=r['group'],r['case']
        folder=Path(r['protocol']).stem
        if folder not in ('Coupling','Oscillation','Multistate'):continue
        spec=json.loads((root/r['protocol']).read_text())
        batch=unique([b for b in spec['batches'] if b['group']==g])
        cell=unique([x for x in batch['cases'] if x['id']==c])
        multi=g=='Multistate' or g.startswith('Reset_')
        field='distal_au' if multi else 'body_au'
        t,v=signal(r,3)
        out_t,out=signal(r,2 if multi else 1)
        mat=events(out_t,out)
        check(np.array_equal(out_t,t) and len(mat)==int(r['matlab_n']),r)
        v/=cell['Ns']
        path='Results/'+folder+'/'
        for hz in batch['hz']:
            with np.load(root/path/f'{g}-{c}-{hz}.npz') as d:
                trial=[x for x in read(path+'Repeat') if (x['group'],x['cell'],int(x['Hz']))==(g,c,hz)]
                check(sorted(x['trial'] for x in trial)==['1','2'] and
                      {x['numeric_sha256'] for x in trial}=={checksum(d)},trial)
                grid=np.r_[0,d['end_s']]
                check(np.allclose(grid,np.arange(len(grid))/hz,rtol=0,atol=1e-14),g)
                validate_inputs(r,d,hz,multi)
                signals=[(t,v),(grid,np.r_[0,d[field]]),(grid,np.r_[0,d['ref_'+field]])]
                spikes=[mat,*relay_events(d,hz)]
                values=[]
                for name,i,j in [('MP',0,1),('MA',0,2),('PA',1,2)]:
                    a,b=spikes[i],spikes[j]
                    gap=1000*np.max(abs(a-b)) if len(a)==len(b) else None
                    result=metrics(*signals[i],*signals[j])
                    check(np.isfinite(result[0]),r)
                    detail.append([r['series'],g,c,hz,field,name,len(a),len(b),gap,*result])
                    values.append(result[0])
                summary.append([r['series'],g,c,hz,field,*values,max(values),max(values)<=limit])
    check(len(detail)==132 and len(summary)==44,len(detail))
    return detail,summary

if __name__=='__main__':
    d,s=generate()
    table(dest+'Pairs','series group cell Hz signal pair count_left count_right event_ms maximum_au at_ms first_over_ms rms_right_grid_au peak_delta_au peak_left_ms peak_right_ms max_left_grid_au max_right_grid_au',d)
    table(dest+'Comparison','series group cell Hz signal MP MA PA maximum_au pass_curve',s)
    table(dest+'Boundary','Hz cell number native_ms reference_ms delta_ns boundary_ms native_relative_ns reference_relative_ns distinct_ticks first_level_difference_ms',boundary())
    for x in s:
        if x[3]==(128000 if x[1]=='Pairs' else 32000):print(x[1],x[2],*x[5:8])
