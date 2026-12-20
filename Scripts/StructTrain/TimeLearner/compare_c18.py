"""One C18 attempt. Read the stored projects first, then compare fixed solutions."""
from pathlib import Path
import json
import subprocess
import sys
from .allocate_c18 import BINARY, METHODS, verify, forecast, scheduled
from .check_c18_controls import verify as controls
from .common_temporal_allocation import contrast_group, training_controls
from .compare_c16 import groups, pair_ticks, windows
from .compare_c16r import changed
from .compare_c17 import replay, prefix, check_prediction
from .compare_packet_families import native
from .compare_packet_restricted import freeze_lines, table
from .packet_family_study import PHASES, read, require, sealed, sha


def overlap(starts, reference):
    """Count tuples, not individual onset times. The known target is excluded."""
    distinct=set(map(tuple,starts))
    origin=set(map(tuple,reference))
    return dict(total=len(starts),distinct=len(distinct),matches=len(distinct & origin),
                matched_packets=sum(tuple(s) in origin for s in starts))


def axon(root,tmp,m,r,rows,d):
    x=r['request']
    level=r['model']['threshold']
    require(x.get('synapse_ohms',[86000000]*4)==[86000000]*4,'nonuniform synapses')
    paths=x.get('unit_links',x.get('delays'))
    params=[*paths,x['gain'],x['turn_on'],level]
    auxiliary=[q.ticks for q in training_controls(d.target.ticks)]
    calibration=[q.ticks for q in d.calibration]
    lines=[params,*calibration,*auxiliary,*[z['ticks'] for z in rows]]
    data=''.join(' '.join(map(str,line))+'\n' for line in lines)
    s=subprocess.check_output([tmp/'replay_c18_axon'],text=True,input=data,timeout=240)
    obs=[line.split() for line in s.splitlines()]
    require(len(obs)==17+7+33 and all(len(line)==10 for line in obs),'stem records')
    starts=[list(map(int,line[2:6])) for line in obs]
    pos,=[i for i,z in enumerate(rows) if z['kind']=='target']
    neg=[k for k in range(len(rows)) if k!=pos]
    require(starts[0]==starts[24+pos],'target onset')
    if 'stem' in r:require(starts[0]==r['stem'],'training onset')
    measured=m in ('A-sync','A-joint','A-coupled')
    if measured:
        raw=freeze_lines(root,m,r,rows).splitlines()[1:]
        require(len(raw)==33 and all(line.split()[4:]==ref[2:]
                                    for line,ref in zip(raw,obs[24:])),'native transitions')
    peaks=[]
    for z,item in zip(rows,obs[24:]):
        tick,peak=int(item[0]),float(item[1])
        require(tick==(z['spikes'] or [-1])[0],'first crossing')
        if not z['spikes']:require(abs(peak-z['peak'])<1e-10,'silent peak')
        peaks.append(peak)
    i=max(neg,key=peaks.__getitem__)
    require(abs(peaks[pos]-r['model']['late_max'])<1e-10,'target peak')
    r.update(observed=33,threshold=level,cold=True,onsets=rows[pos]['spikes'],
             latency_ms=[(t-520)/20 for t in rows[pos]['spikes']],
             fp_inputs=[rows[k]['ticks'] for k in neg if rows[k]['spikes']],
             false_by_group=groups(rows),free_negative_input=rows[i]['ticks'],
             free_target=peaks[pos],free_negative=peaks[i],threshold_gap=peaks[pos]-peaks[i],
             minimum_percent=100*(1-peaks[i]/level),target_percent=100*(peaks[pos]/level-1))
    r['fp']=len(r['fp_inputs'])
    r['training_gap']=r['model']['stability']['high']-r['model']['stability']['low']
    probe=[starts[24+k] for k in neg]
    r['timing']=dict(measured_test=measured,calibration=starts[:17],controls=starts[17:24],
                     test=starts[24:],target=starts[0],arrivals=[s+n+40 for s,n in zip(starts[0],paths)],
                     vs_target=overlap(probe,starts[:1]),vs_calibration=overlap(probe,starts[1:17]),
                     vs_controls=overlap(probe,starts[17:24]),vs_all=overlap(probe,starts[:24]))
    return peaks


def pairwise(root,records,m,n):
    differences=changed(records[m],records[n])
    count=0
    for phase in PHASES:
        left=list(windows(root/m/(m+'-'+phase)))
        right=list(windows(root/n/(n+'-'+phase)))
        require(len(left)==len(right)==(1 if phase=='cold' else 11),'window count')
        count+=sum(x!=y for x,y in zip(left,right))
    return dict(differences,different_traces=count)


def compare(root,tmp):
    c,d,h=sealed(root)
    distance=verify(root,root.parent/'C17')
    for f,val in read(root/'declaration.json')['reader_versions'].items():
        require(sha(Path(__file__).parent/f)==val,'preregistered reader')
    prior=controls(root/'open',root.parent,root/'fit',tmp)
    require(prior==read(root/'open/result.json'),'prior controls')
    pred=forecast(root,tmp)
    require(pred==read(root/'prediction.json'),'forecast')
    methods=scheduled(pred)
    exp=read(root/'experiment.json')
    require(exp['methods']==methods and exp['binary']==BINARY and
            exp['design']==c['design'] and exp['sealed']==c['sealed'],'schedule')
    results,records,free={},{},{}
    for m in METHODS:
        if m not in methods:
            require(m=='A-if' and not (root/m).exists(),'missing run')
            results[m]=dict(alias='A-S',observed=0,fp=None)
            records[m]=[]
            continue
        r,rows=native(root,m)
        check_prediction(pred[m],r)
        results[m]=r
        records[m]=rows
        if not rows:
            if 'pair' in r:r['peak_ticks']=pair_ticks(root/m/(m+'-train'),r['pair'])
            continue
        require([z['ticks'] for z in rows]==[x.ticks for x in d.test],'test identity')
        if m.startswith('D-'):
            free[m]=replay(root,tmp,m,r,rows)
            if m=='D-full':r['prefix']=prefix(root,d)
        else:
            free[m]=axon(root,tmp,m,r,rows,d)
    contrasts={}
    for m,ref in [('D-tip','D-RC'),('D-gap','D-RC'),('D-full','D-RC'),
                  ('A-joint','A-S'),('A-sync','A-S'),('A-full','A-S'),('A-RC','A-S')]:
        if m in free and ref in free:
            contrasts[ref+' to '+m]=pairwise(root,records,ref,m)
    if 'D-tip' in free and 'A-joint' in free:
        contrasts['D-tip to A-joint']=changed(records['D-tip'],records['A-joint'])

    def spikes(m,i):
        if m not in methods:return 'see A-S'
        return json.dumps(records[m][i]['spikes']) if records[m] else 'refused'
    table([[json.dumps(q.ticks),contrast_group(d.target,q),
            *[spikes(m,i) for m in METHODS],*[free[m][i] for m in free]]
           for i,q in enumerate(d.test)],tmp/'pairs.csv',
          ['ticks','group',*METHODS,*[m+' free peak' for m in free]])
    cols=('alias training_windows train_wall train_cpu error observed onsets fp threshold '
          'training_gap threshold_gap target_percent minimum_percent cpu').split()
    table([[m,*[results[m].get(k) for k in cols]] for m in METHODS],
          tmp/'comparison.csv',['method',*cols])
    return dict(design=c['design'],sealed=c['sealed'],target=d.target.ticks,distance=distance,
                excluded=len(h),results=results,contrasts=contrasts,controls=prior)


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
