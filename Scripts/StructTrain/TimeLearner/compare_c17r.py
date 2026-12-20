"""Paired C17R. Old results are re-read, never counted as new attempts."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
from .allocate_c17 import METHODS
from .common_temporal_allocation import contrast_group
from .compare_c16 import check_replay
from .compare_c16r import changed, reconstruct
from .compare_packet_families import native
from .compare_packet_restricted import freeze_lines, table
from .packet_family_study import require, read, sealed, sha, digest
from .guard_c17r import verify, compatibility
from .history_c17r import history, source_check, attribution
from .predict_c17r import PARENT, NEW, forecast


def tip_input(path):
    a=json.loads(read(path/'D-gap'/'training.json')['model'])['request']
    row=[*a['ticks'],a['site'],a['length'],a.get('middle_contacts',2),a['resistance'],
         a['shared_resistance'],a['middle_scale'],a['distal_scale']]
    return ' '.join(map(str,row))+'\n'


def controls(root,tmp):
    # Reconstruct the controls from the original calibration inputs, with
    # no recognition examples. D327 and the autonomous D-tip fit differ.
    folder=root/'open'
    jobs=[]
    for task in ('C17','C16','S25-N'):
        path=root.parent/('S25/S25-N' if task=='S25-N' else task)
        a=read(path/'A-S/A-S-train.json')
        require(a['train'] and not a['inputs'] and len(a['calibration'])==16,'training only')
        text=''.join(' '.join(map(str,row))+'\n' for row in [a['target'],*a['calibration']])
        require(text==(folder/(task+'.in')).read_text(),'control data')
        for side in ('D','A') if task=='C17' else ('A',):
            name='D.txt' if side=='D' else 'A-'+task+'.txt'
            mode='D-tip' if side=='D' else 'A-joint'
            jobs.extend([('check_c17r_controls',side,name,text,0),
                         ('check_c17r_fit',mode,task+'-'+side+'.ref',text,0)])
    # C16-D is an additional open regression after the C17R protocol.
    jobs.append(('check_c17r_fit','D-tip','C16-D.ref',(folder/'C16.in').read_text(),2))
    for task in ('C16R','C17'):
        jobs.append(('check_c17r_tip',None,task+'-tip.txt',tip_input(root.parent/task),0))

    def reproduce(job):
        tool,mode,file,text,code=job
        cmd=[tmp/tool]+([mode] if mode else [])
        r=subprocess.run(cmd,input=text,text=True,capture_output=True,timeout=240)
        require(r.returncode==code and r.stdout==(folder/file).read_text(),'calculation '+file)
        if code:require(r.stdout.strip()=='refused middle pair constraints','fallback refusal')
        return file,r.stdout

    out={}
    with ThreadPoolExecutor(max_workers=5) as pool:
        for name,values in pool.map(reproduce,jobs):
            if name.endswith('.ref'):continue
            if name.endswith('-tip.txt'):
                out[name[:-4]]=[list(map(float,row.split())) for row in values.splitlines()]
                continue
            key='C17-D' if name=='D.txt' else name[2:-4]+'-A'
            out[key]={}
            for row in values.splitlines():
                state,item,*rest=row.split()
                out[key].setdefault(state,{})[item]=list(map(float,rest))
    return out


def threshold_bounds(rows,center):
    # Necessary interval for one fixed level, NOT an extra calibration.
    # A probe maximum is obtained without the post-spike reset.
    bounds={}
    for name in ('reset','prior','together'):
        subset=[q for q in rows if name=='together' or q['preceding']==(name=='prior')]
        positive=[q['free_peak'] for q in subset if q['ticks']==center]
        negative=[q['free_peak'] for q in subset if q['ticks']!=center]
        require(len(positive)==len(negative)==(2 if name=='together' else 1),'history contrast')
        low,high=max(negative),min(positive)
        bounds[name]=dict(lower=low,upper=high,gap=high-low)
    return bounds


def compare(root,tmp):
    parent=root.parent/'C17'
    protocol=read(root/'protocol.json')
    for f,h in protocol['reader'].items():
        require(sha(Path(__file__).parent/f)==h,'reader changed')
    ref=forecast(root)
    c,d,_=sealed(root)
    prev=read(parent/'summary.json')
    conf=read(root/'experiment.json')
    require(protocol['known'] and protocol['binary']==conf['binary']
            and conf['methods']==list(NEW) and protocol['parent']==PARENT==sha(parent/'manifest.json')
            and protocol['forecast']==sha(root/'prediction.json') and ref==read(root/'prediction.json')
            and all(c[k]==prev[k]==conf[k]==protocol[k] for k in ('sealed','design')),'protocol')
    for f,h in read(parent/'manifest.json').items():
        require(sha(parent/f)==h,'C17 predecessor file')
    source_check(root/'fit')
    initial=root/'history/A-joint/A-joint-history'
    require(read(initial/'usage.json')['binary']=='59e18254f123c67a07e1a3c6ddba22ec7b3b6cb5503b28bc96f06d0ee7c579ee' and
            read(initial.with_suffix('.json'))['model']==read(root/'A-joint/training.json')['model'],
            'first source attempt')
    from .packet_family_study import properties
    failure=properties(initial)
    require(failure['PacketPhase']=='Failed' and failure['PacketError'].strip()=='DatasetMatrix:MatrixData' and failure['PacketWindows']=='2',
            'incomplete five-input source')
    compatibility(root)
    with ThreadPoolExecutor(max_workers=1) as pool:
        checks=pool.submit(controls,root,tmp)
        result=paired(root,parent,tmp,ref,prev,c,d)
        result['controls']=checks.result()
        return result


def paired(root,parent,tmp,ref,prev,c,d):
    old=prev['results']
    results,records,free={},{},{}
    for m in METHODS:
        if m=='A-if':
            require(not (parent/m).exists() and old[m]['observed']==0,'conditional variant')
            records[m]=[]
        else:
            r,rows=native(parent,m)
            require(all(digest(v)==digest(old[m][k]) for k,v in r.items() if k not in ('fp','observed')),
                    'original training')
            if rows:
                require([z['ticks'] for z in rows]==[x.ticks for x in d.test] and
                        old[m]['fp_inputs']==[list(z['ticks']) for z in rows
                        if z['kind']!='target' and z['spikes']] and
                        old[m]['onsets']==next(z['spikes'] for z in rows if z['kind']=='target'),
                        'original spikes')
            records[m]=rows
        results[m]=old[m]
    for m in NEW:
        r,rows=native(root,m)
        records[m]=rows
        results[m]=r
        if not rows:continue
        require([z['ticks'] for z in rows]==[x.ticks for x in d.test],'test order')
        free[m]=reconstruct(root,m,r,rows,tmp,ref[m])
        r['paired']={k:changed(records[k],rows) for k in METHODS if k[0]==m[0] and records[k]}
        r['guard']=verify(root,m)
        if m=='A-joint':
            data=freeze_lines(root,m,r,rows)
            output=subprocess.check_output([tmp/'replay_packet_restricted'],text=True,
                                           input=data,timeout=240)
            check_replay(rows,output)
            original=old['A-sync']['request']
            t=r['request']
            require(all(t[k]==original[k] for k in ('center','gain','turn_on','synapse_ohms'))
                    and [a-b for a,b in zip(t['unit_links'],original['unit_links'])]==[0,-1,-1,0],
                    'unexpected axon change')
        else:
            original=old['D-gap']['request']
            t=r['request']
            require(set(original)==set(t) and
                    {k for k in original if original[k]!=t[k]}=={'threshold','shared_resistance'},
                    'unexpected branch change')
        r['history']=history(root,m,tmp/'check_c17r_history')
        r['history_bounds']=threshold_bounds(r['history'],list(d.target.ticks))
        if m=='A-joint':
            r['attribution']=attribution(root,m,tmp/'check_c17r_history',rows,r['model'],r['history'])
    joint=changed(records[NEW[0]],records[NEW[1]]) if all(records[m] for m in NEW) else None
    order=(*METHODS[:5],NEW[0],*METHODS[5:],NEW[1])
    table([[json.dumps(q.ticks),contrast_group(d.target,q),
            *[json.dumps(records[m][i]['spikes']) if records[m] else
              ('not run' if m=='A-if' else 'refused') for m in order],
            *[free[m][i] if m in free else None for m in NEW]]
           for i,q in enumerate(d.test)],tmp/'pairs.csv',
          ['ticks','group',*order,'D-tip free peak','A-joint free peak'])
    cols=('training_windows train_wall train_cpu error observed onsets fp threshold training_gap '
          'target_percent threshold_gap minimum_percent cpu').split()
    table([['C17R' if m in NEW else 'C17',m,*[results[m].get(k) for k in cols]] for m in order],
          tmp/'comparison.csv',['source','method',*cols])
    cols='ticks preceding source output_ticks relative_spikes first free_tick free_peak excess before late starts'.split()
    table([[m,*[entry[k] for k in cols]] for m in NEW for entry in results[m].get('history',[])],
          tmp/'history.csv',['method',*cols])
    return dict(known_target=True,design=c['design'],sealed=c['sealed'],target=d.target.ticks,
                results=results,changes_D_tip_to_A_joint=joint)


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
