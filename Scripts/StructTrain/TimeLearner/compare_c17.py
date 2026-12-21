"""Reconstruct the first C17 attempt. Keep the extra controls out of the blind panel."""
import json
from pathlib import Path
import subprocess
import sys
from .allocate_c17 import forecast, verify, scheduled, METHODS, BINARY
from .c17_controls import controls
from .guard_c17 import verify as guard, NODES
from .compare_c16 import groups, pair_ticks, windows
from .compare_c16r import changed
from .compare_packet_families import native
from .compare_packet_restricted import table
from .packet_family_study import PHASES, properties, observation, read, require, sealed, sha
from .packet_project_reader import ROW
from .packet_project_allocation import check_live_prefix, live_summary
from .common_temporal_allocation import contrast_group


def replay(root,tmp,m,r,rows):
    # Evaluate the stored branch at the calibrated threshold. Retain all
    # native spikes. Only the first crossing is checked by the no-reset solver.
    q=r['request']
    level=r['model']['threshold']
    if m=='D-eighths':
        cmd=[tmp/'replay_eighths']
        b=[q['site'],q['length'],q['tip_eighths'],q['middle_eighths'],level]
    elif m in ('D-fixed','D-displaced') or (m=='D-policy' and r['model']['policy_source']==18):
        from .fixed_layout import arguments
        b=arguments(q,level)
        cmd=[tmp/'replay_fixed']
    else:
        cmd=[tmp/'packet_baselines','test']
        b=[1,level,q['site'],q['length'],q.get('tip',0),q.get('middle_contacts',2),
           q['resistance'],q.get('shared_resistance',86000000),q['middle_scale'],q['distal_scale']]
    text=''.join(' '.join(map(str,row))+'\n' for row in [b,*[z['ticks'] for z in rows]])
    out=subprocess.check_output(cmd,input=text,text=True,timeout=240)
    require(len(out.splitlines())==len(rows)==33,'test length')
    free=[]
    for z,line in zip(rows,out.splitlines()):
        tick,peak=line.split()
        require(int(tick)==(z['spikes'] or [-1])[0],'first crossing')
        if not z['spikes']:
            require(abs(float(peak)-z['peak'])<1e-10,'silent peak')
        free.append(float(peak))
    pos,=[i for i,z in enumerate(rows) if z['kind']=='target']
    neg=[i for i in range(len(rows)) if i!=pos]
    i=max(neg,key=free.__getitem__)
    require(abs(free[pos]-r['model']['late_max'])<1e-10,'target peak')
    r.update(observed=33,threshold=level,cold=True,onsets=rows[pos]['spikes'],
             latency_ms=[(t-520)/20 for t in rows[pos]['spikes']],
             fp_inputs=[rows[k]['ticks'] for k in neg if rows[k]['spikes']],
             false_by_group=groups(rows),free_negative_input=rows[i]['ticks'],
             free_target=free[pos],free_negative=free[i],threshold_gap=free[pos]-free[i],
             minimum_percent=100*(1-free[i]/level),target_percent=100*(free[pos]/level-1))
    r['fp']=len(r['fp_inputs'])
    r['training_gap']=r['model']['stability']['high']-r['model']['stability']['low']
    return free


def prefix(root,d):
    f=root/'D-full'
    a=read(f/'training.json')
    cue=json.loads(a['model'])['prefix']
    record,rows=[],[]
    for phase in PHASES:
        run=f/('D-full-'+phase)
        block,_,_,_=observation(run,run.with_suffix('.json'))
        ticks=json.loads(properties(run)['PacketPrefixTicks'])
        record.append(check_live_prefix(block,cue,ticks))
        if phase=='cold':cold,=block
        else:rows.extend(block)
    return live_summary(rows,cold,d,a,read(f/'result.json'),record)


def diagnose(root,tmp,d):
    text=' '.join(map(str,d.target.ticks))+'\n'
    values=subprocess.check_output([tmp/'diagnose_c17'],text=True,input=text,timeout=240)
    require(values==(root/'training_paths.txt').read_text(),'changed training diagnostic')
    lines=values.splitlines()
    result={}
    pair=read(root/'A-sync/training.json')['pair']
    for i,raw in enumerate(windows(root/'A-sync/A-sync-train')):
        label='foil' if i else 'target'
        tick=int(lines[6*i].split()[3])
        v=[x[3] for x in ROW.iter_unpack(raw)]
        paths=[list(map(float,x.split())) for x in lines[6*i+1:6*i+5]]
        require(abs(v[tick]-pair['low' if i else 'high'])<1e-12,'native peak')
        for field,k in [(6,637),(8,636)]:
            require(abs(sum(p[field] for p in paths)-v[k])<1e-12,'measured voltage')
        selected=list(map(float,lines[6*i+5].split()[1:]))
        result[label]=dict(tick=tick,peak=v[tick],selected=selected[1],residual=selected[3],
                           arrivals=[int(p[2]) for p in paths],path2_residual=paths[1][5],
                           at_637=v[637],at_636=v[636])
    for key,line in zip(('strict','full'),lines[12:]):
        name,x,y,hi,lo,tick,ohm,scale=line.split()
        require(name==key,'branch diagnostic')
        result[key]=dict(ticks=[20,int(x),int(y),520],high=float(hi),low=float(lo),
                         peak_tick=int(tick),shared_resistance=int(ohm),distal=float(scale))
    return result


def check_prediction(pred, item):
    """Match the pre-run forecast to the refusal stage or actual training gap."""
    error=item['error']
    if 'training' not in pred:
        require(error and error==pred.get('refused') and item['training_windows']==0,
                'construction stage')
        return
    low,high,limiter=pred['training'].split()
    if error:
        require(pred.get('refused')=='training gap' and error=='packet_training_gap'
                and item['training_windows']==2,'pair stage')
        actual=item['pair']
    else:
        require('refused' not in pred and item['training_windows']==51,'admission stage')
        actual=item['model']['stability']
        require(int(limiter)==actual['limiter'],'limiting constraint')
    require(abs(float(low)-actual['low'])<1e-12 and abs(float(high)-actual['high'])<1e-12,
            'predicted peaks')


def compare(root,tmp):
    c,d,h=sealed(root)
    distance=verify(root,root.parent/'C16')
    for f,val in read(root/'declaration.json')['reader_versions'].items():
        require(sha(Path(__file__).parent/f)==val,'preregistered reader')
    require(controls(root/'open',root.parent)==read(root/'open/control.json'),'open controls')
    pred=forecast(root,tmp)
    require(pred==read(root/'prediction.json'),'forecast')
    methods=scheduled(pred)
    exp=read(root/'experiment.json')
    require(exp['methods']==methods and exp['binary']==BINARY and
            exp['design']==c['design'] and exp['sealed']==c['sealed'],'schedule')
    diag=diagnose(root,tmp,d)
    results,records,free={},{},{}
    for m in METHODS:
        if m not in methods:
            require(m=='A-if' and not (root/m).exists(),'missing run')
            results[m]=dict(error='not scheduled: same call as A-S',observed=0,fp=None)
            records[m]=[]
            continue
        r,rows=native(root,m)
        check_prediction(pred[m],r)
        results[m]=r
        records[m]=rows
        if not rows:
            if 'pair' in r:r['peak_ticks']=pair_ticks(root/m/(m+'-train'),r['pair'])
            continue
        require(m.startswith('D-') and [z['ticks'] for z in rows]==[x.ticks for x in d.test],
                'test identity')
        free[m]=replay(root,tmp,m,r,rows)
        if m=='D-full':r['prefix']=prefix(root,d)
        if m in NODES:
            r['guard']=guard(root,m)
            detail=diag['full' if m=='D-full' else 'strict']
            require(r['guard']['ticks']==detail['ticks'] and
                    r['request']['shared_resistance']==detail['shared_resistance'] and
                    r['request']['distal_scale']==detail['distal'] and
                    bool(r['guard']['spikes'])==(detail['low']>=r['threshold']),'guard check')
    diffs={}
    for m in free:
        if m=='D-gap':continue
        mismatches=[]
        for phase in PHASES:
            a=list(windows(root/m/(m+'-'+phase)))
            b=list(windows(root/'D-gap'/('D-gap-'+phase)))
            require(len(a)==len(b)==(1 if phase=='cold' else 11),'window count')
            mismatches.extend([phase,i] for i,(x,y) in enumerate(zip(a,b)) if x!=y)
        diffs[m]=dict(changed(records['D-gap'],records[m]),different_traces=mismatches)
    def spikes(m,i):
        if m not in methods:return 'not run'
        return json.dumps(records[m][i]['spikes']) if records[m] else 'refused'
    table([[json.dumps(q.ticks),contrast_group(d.target,q),
            *[spikes(m,i) for m in METHODS],*[free[m][i] for m in free]]
           for i,q in enumerate(d.test)],tmp/'pairs.csv',
          ['ticks','group',*METHODS,*[m+' free peak' for m in free]])
    cols='training_windows train_wall train_cpu error observed onsets fp threshold training_gap threshold_gap minimum_percent cpu'.split()
    table([[m,*[results[m].get(k) for k in cols]] for m in METHODS],
          tmp/'comparison.csv',['method',*cols])
    return dict(design=c['design'],sealed=c['sealed'],target=d.target.ticks,distance=distance,
                excluded=len(h),results=results,changes_from_D_gap=diffs,diagnostics=diag)


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
