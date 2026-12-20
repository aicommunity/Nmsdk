"""C16R: open paired follow-up. No allocation, calibration or model search here."""
import json
from pathlib import Path
import subprocess
import sys
from .allocate_c16 import METHODS
from .common_temporal_allocation import contrast_group
from .compare_c16 import check_replay, groups, windows
from .compare_packet_families import native
from .compare_packet_restricted import freeze_lines, table
from .packet_family_study import require, observation, read, properties, sealed, sha, digest
from .predict_c16r import prediction

NEW=('D-gap','A-sync')


def validate_compat(root):
    folder=root/'compat'
    previous=folder/'previous/D-R-cold'
    require(sha(previous.with_suffix('.json'))==
            'd958265907fb2135c2e9c11a86d688fec4c4bcfed004f85d70029ebc6c27a766'
            and sha(previous/'usage.json')==
            'c764ba80781a53a03be76da7facbe7aba1299466131e5d04ed3287e81a877123','C15 D-R identity')
    binary=read(root/'experiment.json')['binary']
    for m in ['D-R','A-S','A-full','A-wrong']:
        new=folder/m/(m+'-cold')
        ref='A-S' if m=='A-wrong' else m
        old=previous if m=='D-R' else root.parent/'C16'/ref/(ref+'-cold')
        params=read(old.with_suffix('.json'))
        params.update(binary=binary,node=11 if m in ('D-R','A-S') else 4)
        if m=='A-wrong':
            params['baseline']=4
        require(params==read(new.with_suffix('.json')),'compatibility job drift')
        if m=='A-wrong':
            usage=read(new/'usage.json')
            require(usage['code']==0 and usage['binary']==binary and
                    usage['task']==sha(new.with_suffix('.json')) and
                    usage['parameters']==sha(new/'Parameters_00.xml') and not usage['raw'] and
                    properties(new)['PacketError']=='packet_model_mismatch' and
                    properties(new)['PacketWindows']=='0','wrong family not rejected')
            continue
        _,model,_,graph=observation(old,old.with_suffix('.json'))
        _,loaded,_,loaded_graph=observation(new,new.with_suffix('.json'))
        require(graph==loaded_graph and loaded==model and list(windows(new))==list(windows(old)),
                'saved model changed')


def changed(a,b):
    require(len(a)==len(b)==33 and all(x['ticks']==y['ticks'] for x,y in zip(a,b)),
            'different order')
    return dict(removed=[x['ticks'] for x,y in zip(a,b) if x['spikes'] and not y['spikes']],
                added=[x['ticks'] for x,y in zip(a,b) if not x['spikes'] and y['spikes']],
                shifted=[x['ticks'] for x,y in zip(a,b) if x['spikes'] and y['spikes']
                         and x['spikes']!=y['spikes']])


def reconstruct(root,m,r,rows,tmp,ref):
    # Independent reference from S25, at fixed parameters. Compute the full
    # potential without reset as well as the first crossing of the actual level.
    level=r['model']['threshold']
    lines=[' '.join([ref['settings'][0],str(level),ref['settings'][2:]])]
    text='\n'.join(lines+[' '.join(map(str,z['ticks'])) for z in rows])+'\n'
    out=subprocess.check_output([tmp/'packet_baselines','test'],input=text,text=True,timeout=240)
    check_replay(rows,out)
    peaks=[float(a.split()[1]) for a in out.splitlines()]
    pos,=[i for i,z in enumerate(rows) if z['kind']=='target']
    neg=[i for i in range(len(rows)) if i!=pos]
    i=max(neg,key=peaks.__getitem__)
    require(abs(peaks[pos]-r['model']['late_max'])<1e-10,'target peak')
    r.update(observed=33,threshold=level,cold=True,onsets=rows[pos]['spikes'],
             latency_ms=[(t-520)/20 for t in rows[pos]['spikes']],
             fp_inputs=[rows[k]['ticks'] for k in neg if rows[k]['spikes']],
             false_by_group=groups(rows),free_negative_input=rows[i]['ticks'],
             free_target=peaks[pos],free_negative=peaks[i],threshold_gap=peaks[pos]-peaks[i],
             minimum_percent=100*(1-peaks[i]/level),target_percent=100*(peaks[pos]/level-1))
    r['fp']=len(r['fp_inputs'])
    if m=='A-sync':
        data=freeze_lines(root,m,r,rows)
        observed=subprocess.check_output([tmp/'replay_packet_restricted'],text=True,
                                         input=data,timeout=240)
        check_replay(rows,observed)
        r['timing']=[]
        for k,line in enumerate(data.splitlines()[1:]):
            starts=list(map(int,line.split()[4:8]))
            arrival=[s+n+40 for s,n in zip(starts,r['request']['unit_links'])]
            r['timing'].append(dict(ticks=rows[k]['ticks'],stem=starts,arrivals=arrival))
    return peaks


def fixed_levels(a,b):
    # Post-experiment attribution only. Apply neither value to a simulator.
    # A crossing is determined by the recorded pre-reset maximum. We do not
    # infer latency, multiplicity or a new training threshold from these bounds.
    x,y=a['request'],b['request']
    require(all(x[k]==y[k] for k in ('gain','turn_on','synapse_ohms','center'))
            and x['unit_links'][1]==y['unit_links'][1]+1
            and x['unit_links'][:1]+x['unit_links'][2:]==y['unit_links'][:1]+y['unit_links'][2:],
            'not a one-link comparison')
    levels=[a['threshold'],b['threshold']]
    return dict(levels=levels,
                old_target_above_both=a['free_target']>=max(levels),
                old_foil_above_both=a['free_negative']>=max(levels),
                new_target_above_both=b['free_target']>=max(levels),
                new_foils_below_both=b['free_negative']<min(levels))


def compare(root,tmp):
    parent=root.parent/'C16'
    protocol=read(root/'protocol.json')
    for f,h in protocol['reader'].items():
        require(sha(Path(__file__).parent/f)==h,'reader changed')
    ref=prediction(root)
    require(protocol['known'] and protocol['binary']==read(root/'experiment.json')['binary']
            and protocol['forecast']==sha(root/'prediction.json')
            and ref==read(root/'prediction.json'),'unverified forecast')
    for f,h in read(parent/'manifest.json').items():
        require(sha(parent/f)==h,'C16 predecessor file')
    validate_compat(root)
    _,d,_=sealed(root)
    old=read(parent/'summary.json')['results']
    results,records,free={},{},{}
    for m in METHODS:
        r,rows=native(parent,m)
        require(all(digest(v)==digest(old[m][k]) for k,v in r.items() if k not in ('fp','observed')),
                'training reference')
        if rows:
            require(old[m]['fp_inputs']==[list(z['ticks']) for z in rows
                    if z['kind']!='target' and z['spikes']] and
                    old[m]['onsets']==next(z['spikes'] for z in rows if z['kind']=='target'),
                    'reference spikes')
        results[m]=old[m]
        records[m]=rows
    for m in NEW:
        r,rows=native(root,m)
        records[m]=rows
        results[m]=r
        if not rows:continue
        require([z['ticks'] for z in rows]==[x.ticks for x in d.test],'test order')
        free[m]=reconstruct(root,m,r,rows,tmp,ref[m])
        r['paired']={k:changed(records[k],rows) for k in METHODS if k[0]==m[0] and records[k]}
    if records['A-sync']:
        results['A-sync']['fixed_levels']=fixed_levels(results['A-S'],results['A-sync'])
    if all(records[m] for m in NEW):
        joint=changed(records['D-gap'],records['A-sync'])
    else:
        joint=None
    order=(*METHODS[:4],NEW[0],*METHODS[4:],NEW[1])
    table([[json.dumps(q.ticks),contrast_group(d.target,q),
            *[json.dumps(records[m][i]['spikes']) if records[m] else 'refused' for m in order],
            *[free[m][i] if m in free else None for m in NEW]]
           for i,q in enumerate(d.test)],tmp/'pairs.csv',
          ['ticks','group',*order,'D-gap free peak','A-sync free peak'])
    cols='training_windows train_wall train_cpu error observed onsets fp threshold training_gap threshold_gap minimum_percent cpu'.split()
    table([['C16R' if m in NEW else 'C16',m,*[results[m].get(k) for k in cols]] for m in order],
          tmp/'comparison.csv',['source','method',*cols])
    return dict(known_target=True,design=read(root/'experiment.json')['design'],target=d.target.ticks,
                results=results,changes_D_gap_to_A_sync=joint)


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
