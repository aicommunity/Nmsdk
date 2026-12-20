"""Verify the additional source-only diagnostic using frozen C17R models."""
import gzip
import json
import struct
import subprocess
from hashlib import sha256
from .build_c17r_history import instrument
from .guard_c17r import check_usage
from .compare_c16 import windows
from .packet_family_study import require, read, sha, properties
from .packet_project_reader import ROW, COUNT

HISTORY_BINARY='b59154f4c47dc61d47d7d33dde5be85be813e1032a6eeb9fa4ab62438eb615d4'
SOURCE_SHA='a62032383228604ac9bfaa922de5e4f82bfbb6ec14b3072ede06324b325aecb6'
HEADER=struct.Struct('>ii6d')


def source_check(fit):
    actual=fit/'HistoryControllerB.cpp'
    require(sha(actual)==SOURCE_SHA and
            instrument((fit/'PacketController.cpp').read_text())==actual.read_text(),
            'history source changed')


def expected(model,exe):
    r=model['request']
    if 'site' in r:
        head=[1,model['threshold'],r['site'],r['length'],r.get('middle_contacts',2),
              r['resistance'],r['shared_resistance'],r['middle_scale'],r['distal_scale']]
        t=r['ticks']
    else:
        head=[0,model['threshold'],*r['unit_links']]
        t=r['center']
    text=''.join(' '.join(map(str,row))+'\n' for row in [head,t])
    lines=subprocess.check_output([exe],input=text,text=True,timeout=240)
    out={}
    for line in lines.splitlines():
        j,h,cross,k,peak,excess,before,late,*starts=line.split()
        out[int(j),int(h)]=dict(first=int(cross),free_tick=int(k),free_peak=float(peak),
                                excess=float(excess),before=float(before),late=float(late),
                                starts=list(map(int,starts)))
    require(set(out)=={(0,0),(0,1),(3,0),(3,1)},'history rows')
    return out


def check_trace(data,starts,threshold):
    require(len(data)==ROW.size*COUNT,'short history trace')
    high=False
    spikes=[]
    for i,(time,source,signal,potential,level) in enumerate(ROW.iter_unpack(data)):
        require(abs(time-i/20000)<1.e-9 and level==threshold and
                source==int(any(t<=i<t+20 for t in starts)),'history stimulus or level')
        if signal>0 and not high:spikes.append(i)
        high=signal>0
    return spikes


def history(root,m,exe,*,folder=None,pause=100,binary=HISTORY_BINARY,node=11):
    path=(folder if folder is not None else root/'prior')/m/(m+'-history')
    a=read(root/m/'training.json')
    q=read(root/m/(m+'-cold.json'))
    model=json.loads(a['model'])
    require(model['stability']['limiter']==3 and q['model']==a['model'],'changed limiter')
    t=q['target']
    foil=[t[0],t[1]+1,t[2],t[3]]
    params=dict(q,binary=binary,phase='history',node=node,start=0,inputs=[t,foil]*2)
    cost=check_usage(path,params)
    after=properties(path)
    require(cost['start']>=a['released']-10 and after['PacketModel']==q['model'] and
            after['IsNeedToTrain']=='0' and not after['PacketError'] and
            after['PacketPhase']=='Done' and after['PacketWindows']=='4','history result')
    meta,=cost['raw']
    raw=gzip.open(path/'raw'/(meta['name']+'.gz'),'rb').read()
    require(len(raw)==meta['bytes'] and sha256(raw).hexdigest()==meta['sha'],'history data')
    head,raw=raw.split(b'\n',1)
    info=json.loads(head)
    require(info['version']==2 and info['history_ticks']==pause and
            info['request']==model['request'] and info['frequency']==20000 and
            info['samples']==COUNT,'history header')
    ref=expected(model,exe)
    answers=json.loads(after['PacketResponses'])
    cold,=windows(root/m/(m+'-cold'))
    result=[]
    for index,ticks in enumerate(params['inputs']):
        prior=index>=2
        offset=pause*int(prior)
        starts=([20] if prior else [])+[x+offset for x in ticks]
        stage,slot,level,*isi=HEADER.unpack_from(raw)
        raw=raw[HEADER.size:]
        require(stage==3 and slot==index and level==model['threshold'] and
                isi==[(x-y)/20000 for x,y in zip(starts,[0]+starts)]+([] if prior else [-1]),
                'history matrix')
        data,raw=raw[:ROW.size*COUNT],raw[ROW.size*COUNT:]
        if not index:require(data==cold,'history control drift')
        events=check_trace(data,starts,level)
        spikes=[k-offset for k in events]
        v=[x[3] for x in ROW.iter_unpack(data)]
        e=ref[3*(index%2),int(prior)]
        require(answers[index]==events and (spikes or [-1])[0]==e['first'],'history decision')
        require(not events or events[0]>=offset+t[-1],'early trigger')
        require(abs(v[offset+t[0]-1]-e['before'])<1e-10 and
                abs(v[offset+t[3]-1]-e['late'])<1e-10,'state mismatch')
        if not events:require(abs(max(v)-e['free_peak'])<1e-10,'silent peak')
        if m=='A-joint':
            train=json.loads(after['PacketEvidence'])['stem_trains'][index]
            require([k-offset for k,value in train if value>0]==e['starts'],'history stem')
        result.append(dict(e,ticks=ticks,preceding=prior,source=starts,
                           output_ticks=events,relative_spikes=spikes))
    require(not raw and len(answers)==4,'history length')
    return result

def attribution(root,m,exe,rows,model,history_rows):
    """Two recorded cases and two counterfactual recombinations of stem events."""
    r=model['request']
    text=' '.join(map(str,[0,model['threshold'],*r['unit_links'],*r['center']]))+'\n'
    values=subprocess.check_output([exe,'attribute'],text=True,input=text,timeout=240)
    out={}
    for line in values.splitlines():
        j,previous,shifted,tick,free=line.split()
        record=dict(free_tick=int(tick),free_peak=float(free),crossed=float(free)>=model['threshold'])
        if previous==shifted:
            v=history_rows[2*int(previous)+int(j=='3')]
            require(record['free_tick']==v['free_tick'] and record['free_peak']==v['free_peak']
                    and record['crossed']==bool(v['relative_spikes']),'history contrast')
        out[','.join((j,previous,shifted))]=record
    require(len(out)==8,'attribution grid')
    # Separate distinct external inputs sharing the same four output rises.
    n=0
    aliases=[]
    seen=set()
    for phase in ('part0','part1','part2'):
        p=root/m/(m+'-'+phase)
        trains=json.loads(properties(p)['PacketEvidence'])['stem_trains']
        for train in trains:
            onsets=[k for k,value in train if value>0]
            seen.add(tuple(onsets))
            if onsets==history_rows[1]['starts']:
                aliases.append(list(rows[n]['ticks']))
                require(not rows[n]['spikes'] and
                        abs(rows[n]['peak']-history_rows[1]['free_peak'])<1e-10,'alias')
            n+=1
    require(n==33,'test responses')
    return dict(contrast=out,distinct_test_starts=len(seen),same_starts_as_training_limiter=aliases)
