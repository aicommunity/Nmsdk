"""Reconstruct the frozen C16 comparison, including the failures before admission."""
import gzip
import json
import subprocess
import sys
from pathlib import Path
from .allocate_c16 import METHODS, verify, forecast
from .c16_controls import assess
from .compare_packet_families import native
from .compare_packet_restricted import freeze_lines, table
from .common_temporal_allocation import contrast_group
from .packet_family_study import PHASES, read, require, sealed, sha
from .packet_project_reader import WINDOW, ROW, COUNT


def projection(tmp, target):
    output=subprocess.check_output([tmp/'diagnose_c16'],text=True,
                                   input=' '.join(map(str,target))+'\n')
    fields='site target_peak limiting_panel limiting_peak projection isolated_offset'.split()
    runs=[[],[]]
    for line in output.splitlines():
        v=line.split()
        row=dict(zip(fields,map(int,v[1:7])))
        row.update(gap=float(v[7]),amplitude_error=float(v[8]))
        runs[int(v[0])].append(row)
    require(len(runs[0])==14 and runs[0]==runs[1],'different projection histories')
    return runs[0]


def windows(run):
    meta,=read(run/'usage.json')['raw']
    with gzip.open(run/'raw'/(meta['name']+'.gz'),'rb') as f:
        f.readline()
        while f.read(WINDOW.size):
            data=f.read(ROW.size*COUNT)
            require(len(data)==ROW.size*COUNT,'short trace')
            yield data


def pair_ticks(run,pair):
    peaks=[]
    for i,w in enumerate(windows(run)):
        v=[x[3] for x in ROW.iter_unpack(w)]
        k=max(range(520 if not i else 0,len(v)),key=v.__getitem__)
        require(v[k]==pair['low' if i else 'high'],'different maximum')
        peaks.append(k)
    require(len(peaks)==2,'missing pair')
    return peaks


def check_replay(records,outputs):
    lines=outputs.splitlines()
    require(len(lines)==len(records)==33,'incomplete equation replay')
    for line,z in zip(lines,records):
        tick,peak=line.split()
        require(z['spikes']==([] if int(tick)<0 else [int(tick)]),'equation mismatch')
        if not z['spikes']:
            require(abs(float(peak)-z['peak'])<1e-10,'peak mismatch')


def replay(root,tmp,m,r,records):
    x=r['request']
    require(x['gain']==2.1598832842500046 and x['turn_on']==.019279869369902336,
            'chain replay requires nominal stem')
    p=[0,r['model']['threshold'],*x.get('unit_links',x.get('delays')),
       *x.get('synapse_ohms',[86000000]*4)]
    lines=[p]+[z['ticks'] for z in records]
    text=''.join(' '.join(map(str,row))+'\n' for row in lines)
    outputs=subprocess.check_output([tmp/'packet_baselines','test'],text=True,input=text,timeout=240)
    check_replay(records,outputs)
    # Post-test diagnostic only. This solver calculates the entire signal
    # without resetting it on the first crossing. Do not select a new level.
    free=[float(line.split()[1]) for line in outputs.splitlines()]
    i,=[i for i,z in enumerate(records) if z['kind']=='target']
    j=max((k for k in range(len(free)) if k!=i),key=free.__getitem__)
    require(abs(free[i]-r['model']['late_max'])<1e-10,'free target peak')
    r.update(free_target=free[i],free_negative=free[j],free_negative_input=records[j]['ticks'],
             threshold_gap=free[i]-free[j])
    if m=='A-if':
        observed=freeze_lines(root,m,r,records)
        check_replay(records,subprocess.check_output([tmp/'replay_packet_restricted'],
                     text=True,input=observed,timeout=240))
        r['timing']=[]
        for k in (i,j):
            starts=list(map(int,observed.splitlines()[k+1].split()[4:8]))
            arrivals=[s+n+40 for s,n in zip(starts,x['unit_links'])]
            r['timing'].append(dict(ticks=records[k]['ticks'],stem=starts,arrivals=arrivals))


def groups(rows):
    g={}
    for kind,n in zip(('second','third','both','other'),(4,4,8,16)):
        z=[x for x in rows if x['kind']==kind]
        require(len(z)==n,'wrong group')
        g[kind]=sum(bool(x['spikes']) for x in z)
    return g


def describe(root,tmp,m,d):
    r,records=native(root,m)
    if r['error']:
        if 'pair' in r:
            r['peak_ticks']=pair_ticks(root/m/(m+'-train'),r['pair'])
        return r,[]
    require(len(records)==33 and [x['ticks'] for x in records]==[p.ticks for p in d.test],
            'test identity')
    replay(root,tmp,m,r,records)
    target,=[z for z in records if z['kind']=='target']
    neg=[z for z in records if z['kind']!='target']
    best=max(neg,key=lambda z:z['peak'])
    level=r['model']['threshold']
    r.update(observed=33,onsets=target['spikes'],cold=True,threshold=level,
             fp=sum(bool(z['spikes']) for z in neg),false_by_group=groups(neg),
             fp_inputs=[z['ticks'] for z in neg if z['spikes']],closest=best['ticks'],
             minimum_percent=100*(1-best['peak']/level),
             target_percent=100*(r['model']['late_max']/level-1),
             latency_ms=[(t-d.target.ticks[-1])/20. for t in target['spikes']])
    return r,records


def compare(root,tmp):
    distance=verify(root,root.parent/'S25/S25-N')
    for name,val in read(root/'declaration.json')['reader_versions'].items():
        require(sha(Path(__file__).parent/name)==val,'preregistered reader changed')
    control=assess(root/'open',tmp/'check_c16_controls')
    require(control==read(root/'open/control.json'),'open control')
    pred=forecast(root,tmp)
    require(pred==read(root/'prediction.json'),'forecast')
    c,d,h=sealed(root)
    results,records={},{}
    for m in METHODS:
        results[m],records[m]=describe(root,tmp,m,d)
    require([m for m in METHODS if records[m]]==list(METHODS[4:]),'C16 admissions')
    history=projection(tmp,d.target.ticks)
    for m in METHODS[4:]:
        require(results[m]['free_negative_input']==results[m]['closest'] and
                results[m]['fp_inputs']==[results[m]['closest']],'C16 limiting pair')
    table([[json.dumps(q.ticks),contrast_group(d.target,q),
            *[json.dumps(records[m][i]['spikes']) if records[m] else 'refused' for m in METHODS],
            *[records[m][i]['peak'] if records[m] else None for m in METHODS]]
           for i,q in enumerate(d.test)],tmp/'pairs.csv',
          ['ticks','group',*METHODS,*[m+' peak' for m in METHODS]])
    cols='training_windows train_wall train_cpu error observed onsets fp threshold minimum_percent threshold_gap cpu'.split()
    table([[m,*[r.get(k) for k in cols]] for m,r in results.items()],
          tmp/'comparison.csv',['method',*cols])
    for m in METHODS[5:]:
        r=results[m]
        r['changed_vs_A_S']=[x['ticks'] for x,y in zip(records[m],records['A-S'])
                             if x['spikes']!=y['spikes']]
        diff=[]
        for phase in PHASES:
            a=list(windows(root/m/(m+'-'+phase)))
            b=list(windows(root/'A-S'/('A-S-'+phase)))
            require(len(a)==len(b)==(1 if phase=='cold' else 11),'paired windows')
            diff.extend([phase,i] for i,(x,y) in enumerate(zip(a,b)) if x!=y)
        r['different_rows_vs_A_S']=diff
    return dict(design=c['design'],sealed=c['sealed'],target=d.target.ticks,
                excluded=len(h),distance=distance,projection=history,results=results)


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
