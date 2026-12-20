"""A291. Matched stimulus, fixed stem. Compare normalized responses independently of threshold."""
import json
from pathlib import Path
import sys
import subprocess
from .compare_c16 import check_replay, windows
from .packet_project_reader import ROW
from hashlib import sha256
from .compare_packet_families import native
from .compare_packet_restricted import freeze_lines
from .packet_family_study import require


def compare(folder,tmp):
    ref=None
    meta={}
    summary={}
    scores={}
    outputs={}
    for m in ['A-S','A-RC','A-route']:
        r,rows=native(folder,m)
        require(len(rows)==33,'no matched admission')
        v=r['request']
        meta[m]=v
        obs=[(z['ticks'],z['kind']) for z in rows]
        signals=[sha256(b''.join(w[k+8:k+16] for k in range(0,len(w),ROW.size))).hexdigest()
                 for phase in ('part0','part1','part2') for w in windows(folder/m/(m+'-'+phase))]
        if ref is None:ref=(obs,signals)
        require((obs,signals)==ref and len(signals)==33,'different packets or source inputs')
        if m=='A-route':
            # Only A-route records the common stem on every test presentation.
            text=freeze_lines(folder,m,r,rows)
            check_replay(rows,subprocess.check_output([tmp/'replay_packet_restricted'],
                         input=text,text=True,timeout=240))
        head=[0,r['model']['threshold'],*v['unit_links'],*v['synapse_ohms']]
        data=''.join(' '.join(map(str,line))+'\n' for line in [head,*[z['ticks'] for z in rows]])
        out=subprocess.check_output([tmp/'packet_baselines','test'],input=data,text=True,timeout=240)
        check_replay(rows,out)
        peaks=[float(a.split()[1]) for a in out.splitlines()]
        pos,=[i for i,z in enumerate(rows) if z['kind']=='target']
        target=peaks[pos]
        require(abs(r['model']['late_max']-target)<1e-10,'late peak')
        ix=[i for i in range(len(rows)) if i!=pos]
        strongest=max(ix,key=peaks.__getitem__)
        scores[m]=[1-peaks[i]/target for i in ix]
        outputs[m]=[bool(rows[i]['spikes']) for i in ix]
        summary[m]=dict(links=v['unit_links'],resistors=v['synapse_ohms'],
             level=head[1],target=target,limiter=rows[strongest]['ticks'],peak=peaks[strongest],
             gap=target-peaks[strongest],relative=min(scores[m]),correct_side=sum(t>0 for t in scores[m]),
             target_onsets=rows[pos]['spikes'],fp=sum(outputs[m]))
    a,b,c=[meta[m] for m in ('A-S','A-RC','A-route')]
    require(a['unit_links']==b['unit_links'] and
            sum(x!=y for x,y in zip(a['synapse_ohms'],b['synapse_ohms']))==1 and
            a['synapse_ohms']==c['synapse_ohms'] and
            sum(abs(x-y) for x,y in zip(a['unit_links'],c['unit_links']))==1 and
            all(a[k]==b[k]==c[k] for k in ('gain','turn_on','center')),'intervention')
    for m in ('A-RC','A-route'):
        changes=[x-y for x,y in zip(scores[m],scores['A-S'])]
        summary[m].update(improved=sum(v>1.e-12 for v in changes),
                          reduced=sum(v< -1.e-12 for v in changes),
                          changed_decisions=[rows[ix[j]]['ticks'] for j in range(len(ix))
                                             if outputs[m][j]!=outputs['A-S'][j]])
    return summary


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
