"""D329 and A270. Only old training records, no blind-panel responses."""
import json
import subprocess
from .packet_family_study import require, read, sha

MANIFEST={
    'C16':'1d67a2342c12f2d9db091bd86bd9a3d3d7739b9d9ce92dc9dfec0b8d9595ebd1',
    'C16R':'1fb9cafad863b6ade5594bdb8d53d0988b7d30ef42d1301dc9d26139c013c7b6',
    'C17':'f02b7584ad9e799834cf06fd64d805c2ed3040a7afbea28d01909d873a5398a6',
    'C17R':'84db919bfa8f15f2c364ff27478dc13805c552fcd62ffc7036b3495aedde5a92',
    'C18':'83b386108fc48882c0bc56a1e6089b1b03c4eaf4c08695a1abb721caf01b2cae'}


def source(base,case,name):
    f=base/case
    require(sha(f/'manifest.json')==MANIFEST[case],'manifest '+case)
    require(sha(f/name)==read(f/'manifest.json')[name],'record '+name)
    return f/name


def inputs(base,side):
    def record(case,m):
        a=read(source(base,case,m+'/training.json'))
        return json.loads(a['model']) if m=='D-full' else a['evidence']
    jobs={}
    if side=='D':
        job=read(source(base,'C18','D-RC/D-RC-train.json'))
        require(job['train'] and not job['inputs'] and len(job['calibration'])==16,'training only')
        for m in ['D-R','D-RC','D-unit','D-full']:
            e=record('C18','D-RC' if m=='D-unit' else m)
            r=e['request']
            require(r['ticks']==job['target'] and 'tip' not in r,'geometry')
            h=[r['site'],r['length'],r.get('middle_contacts',2),r['resistance'],r['shared_resistance']]
            h+=([1,1] if m=='D-unit' else [r['middle_scale'],r['distal_scale']])
            jobs[m]=([['D',*r['ticks'],*h],*job['calibration']],None if m=='D-unit' else e)
    else:
        require(side=='A','method')
        for case,sync,joint in [('C16','C16R',None),('C17','C17','C17R'),('C18','C18','C18')]:
            for m,name in [('A-sync',sync),('A-S',case),('A-joint',joint)]:
                if name:
                    e=record(name,m)
                    r=e['request']
                    require(r['gain']==2.1598832842500046 and r['turn_on']==.019279869369902336
                            and r['synapse_ohms']==[86000000]*4,'nonstandard axon')
                    t,h=r['center'],r['unit_links']
                else:
                    # C16 has an equation result only for A-joint, with no new trial.
                    lines=source(base,'C17R','open/C16-A.ref').read_text().splitlines()
                    _,lo,hi,k=lines[0].split()
                    e=dict(stability=dict(low=float(lo),high=float(hi),limiter=int(k)))
                    t=record(case,'A-S')['request']['center']
                    h=list(map(int,lines[2].split()[2:6]))
                jobs[case+'-'+m]=([['A',*t,*h]],e)
    return jobs


def lines(jobs):
    return ''.join(' '.join(map(str,row))+'\n' for rows,e in jobs.values() for row in rows)


def verify(folder,base,exe):
    results={}
    for side in ['D','A']:
        jobs=inputs(base,side)
        data=lines(jobs)
        require(data==(folder/(side+'.in')).read_text(),'changed inputs')
        out=subprocess.check_output([exe/'check_c19_open'],input=data,text=True,timeout=240)
        require(out==(folder/(side+'.txt')).read_text() and len(out.splitlines())==len(jobs),'open calculation')
        for (name,(rows,e)),line in zip(jobs.items(),out.splitlines()):
            hi,lo,k,tick,*extra=line.split()
            r=dict(high=float(hi),low=float(lo),limiter=int(k),peak_tick=int(tick),
                   gap=float(hi)-float(lo),target=rows[0][1:5],settings=rows[0][5:])
            if e:
                q=e['stability']
                require(abs(r['high']-q['high'])<1e-12 and abs(r['low']-q['low'])<1e-12
                        and r['limiter']==q['limiter'],'training gap '+name)
            if side=='D':
                delta,error,limit,index=extra
                r.update(offset=int(delta),amplitude_error=float(error),combined_gap=r['high']-float(limit),
                         combined_limiter=int(index))
            else:
                collision,*starts=map(int,extra)
                if 'first_edges' in e:require(starts==e['first_edges'][0],'onset mismatch')
                arrivals=[a+n+40 for a,n in zip(starts,r['settings'])]
                r.update(collision=collision,starts=starts,arrivals=arrivals,
                         shift=[a-arrivals[-1] for a in arrivals],native='first_edges' in e)
            results[name]=r
    return results
