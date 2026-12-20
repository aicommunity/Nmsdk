"""Audit C20R using both the unchanged C20 training evidence and native C20R observations."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import subprocess
import sys
from .compare_packet_families import native
from .compare_packet_restricted import freeze_lines, table
from .compare_c16 import check_replay, groups, windows
from .compare_c16r import changed
from .compare_c20 import failure
from .allocate_c20 import METHODS
from .guard_c17r import check_usage
from .predict_c20r import forecast, NEW, NODES, PARENT
from .packet_family_study import require, observation, properties, read, sealed, sha, digest
from . import guard_c20

COMPAT={'D-full':11,'D-gap':11,'A-joint':4,'A-S':4,'A-wrong':4}



def regression(root,tmp):
    controls=('C14R-A-if','C19-A-S','C19-D-full','C17R-A-joint')
    data=[json.loads(read(root/'regression'/(k+'.json'))['model'])['request'] for k in controls]
    text=''.join(' '.join(map(str,row.get('center',row.get('ticks'))))+'\n' for row in data)
    output=subprocess.check_output([tmp/'check_c20r_regression'],input=text,text=True,timeout=240)
    ref=[[q['gain'],q['turn_on'],*q['unit_links']] for q in data[:2]]
    ref.append([data[2][k] for k in ('site','length','resistance','shared_resistance','middle_scale','distal_scale')])
    ref.append(data[3]['unit_links'])
    require([list(map(float,x.split()[1:])) for x in output.splitlines()]==ref,'archived parameters')
    return output


def compatibility(root):
    for m,n in COMPAT.items():
        name='A-joint' if m=='A-wrong' else m
        prev=root.parent/'C19'/name/(name+'-cold')
        new=root/'compat'/m/(m+'-cold')
        params=read(prev.with_suffix('.json'))
        params.update(binary=read(root/'experiment.json')['binary'],node=n)
        if name!=m:
            params['baseline']=6
        cost=check_usage(new,params)
        if name!=m:
            require(not cost['raw'] and properties(new)['PacketError']=='packet_model_mismatch'
                    and properties(new)['PacketWindows']=='0','wrong family accepted')
            continue
        _,a,_,ga=observation(prev,prev.with_suffix('.json'))
        _,b,_,gb=observation(new,new.with_suffix('.json'))
        require(a==b and ga==gb and list(windows(prev))==list(windows(new)),
                'changed C19 observations '+m)


def controls(root,tmp,d):
    folder=root/'open'
    text=''.join(' '.join(map(str,row.ticks))+'\n' for row in d.calibration)
    require((folder/'C20.in').read_text()==text,'calibration identity')

    def check(job):
        tool,mode,file=job
        output=subprocess.check_output([tmp/tool,mode],input=text,text=True,timeout=240)
        require(output==(folder/file).read_text(),'equation reconstruction '+file)
    jobs=[('check_c20r_controls',x,x+'.txt') for x in 'DA']
    jobs.extend(('check_c20r_fit',m,m+'.ref') for m in NEW)
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(check,jobs))
    rows=[list(map(float,x.split()[1:])) for x in (folder/'D.txt').read_text().splitlines()
          if x.startswith('step ')]
    require(len(rows)==14 and all(x[7]<0 for x in rows) and rows[1][3:5]==[-6,-8],
            'third neighbour or truncated peak')
    table([[i+1,*v] for i,v in enumerate(rows)],tmp/'steps.csv',
          'step middle distal tip limited_offset local_offset early_tick early_gap third_gap second_gap'.split())
    ref=forecast(root)
    for m in NEW:
        lines=(folder/(m[0]+'.txt')).read_text().splitlines()
        maxima=next(x for x in lines if x.startswith('floor ')).split()[1:]
        require(len([x for x in lines if x.startswith('row ')])==24 and
                list(map(float,maxima))==list(map(float,ref[m]['training'].split())) and
                lines[-1]=='level '+ref[m]['accepted'],'open fit vs native proposal')


def validate(root):
    parent=root.parent/'C20'
    protocol=read(root/'protocol.json')
    conf=read(root/'experiment.json')
    routing=read(root/'guard/routing.json')
    before=root/'open/guard_before.py'
    for f,h in protocol['reader'].items():
        path=Path(__file__).parent/f
        if f=='guard_c20.py':
            require(h==sha(before)==routing['before'] and sha(path)==routing['after'] and
                    path.read_bytes()==before.read_bytes().replace(b'node=NODES[m]',b'node=nodes[m]'),
                    'auxiliary routing')
        else:
            require(sha(path)==h,'reader changed '+f)
    c,d,_=sealed(root)
    prev=read(parent/'summary.json')
    require(protocol['known_target'] and conf['methods']==list(NEW) and
            protocol['binary']==conf['binary'] and protocol['parent']==PARENT==sha(parent/'manifest.json')
            and protocol['forecast']==sha(root/'prediction.json') and
            read(root/'prediction.json')==forecast(root) and
            all(c[k]==prev[k]==conf[k]==protocol[k] for k in ('sealed','design')),'protocol')
    for f,h in read(parent/'manifest.json').items():
        require(sha(parent/f)==h,'prior C20 file '+f)
    old={}
    for m in METHODS:
        v=failure(parent,m,d.target,[list(x.ticks) for x in d.calibration[1:]],read(parent/'prediction.json')[m])
        require(digest(v)==digest(prev['results'][m]),'prior C20 training '+m)
        old[m]=v
    for m in NEW:
        a=read(root/m/'training.json')
        require(a['error'] or a['released']>routing['time'],'premature admission')
    return c,d,old


def replay(root,tmp,m,r,rows):
    level=r['model']['threshold']
    if m=='D-pair':
        settings=forecast(root)[m]['settings']
        text='1 '+str(level)+' '+settings[2:]+'\n'
        text+=''.join(' '.join(map(str,x['ticks']))+'\n' for x in rows)
        command=[tmp/'packet_baselines','test']
    else:
        text=freeze_lines(root,m,r,rows)
        command=[tmp/'replay_packet_restricted']
    out=subprocess.check_output(command,text=True,input=text,timeout=240)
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
    return peaks


def compare(root,tmp):
    c,d,results=validate(root)
    compatibility(root)
    controls(root,tmp,d)
    regression(root,tmp)
    records,peaks={},{}
    for m in NEW:
        r,rows=native(root,m)
        results[m]=r
        records[m]=rows
        r['admitted']=bool(rows)
        if not rows:
            require(not (root/'guard'/m).exists(),'control without admission')
            continue
        require([z['ticks'] for z in rows]==[x.ticks for x in d.test],'different panel')
        peaks[m]=replay(root,tmp,m,r,rows)
        r['guard']=guard_c20.verify(root,m,NODES)
    both=changed(*(records[m] for m in NEW)) if all(records.values()) else None
    if peaks:
        rows=next(v for v in records.values() if v)
        table([[json.dumps(q['ticks']),q['kind'],*[json.dumps(records[m][i]['spikes'])
                if records[m] else 'refused' for m in NEW],
                *[peaks[m][i] if m in peaks else None for m in NEW]] for i,q in enumerate(rows)],
              tmp/'pairs.csv',['ticks','group',*NEW,'D free peak','A free peak'])
    cols='training_windows train_wall train_cpu error observed onsets fp threshold training_gap threshold_gap target_percent minimum_percent cpu'.split()
    table([['C20R' if m in NEW else 'C20',m,*[v['pair']['gap'] if k=='training_gap' and 'pair' in v
           else v.get(k) for k in cols]] for m,v in results.items()],
           tmp/'comparison.csv',['source','method',*cols])
    return dict(known_target=True,design=c['design'],sealed=c['sealed'],target=d.target.ticks,
                results=results,changes_D_to_A=both)


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
