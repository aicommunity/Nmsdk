"""D337/A277. After disclosure only. Test additivity of two recorded one-tick shifts."""
import json
from pathlib import Path
import subprocess
import sys
from .packet_family_study import require, read


def diagnose(folder,tools,series,method):
    src=folder/series/method
    model=json.loads(read(src/'training.json')['model'])
    level=model['threshold']
    req=model['request']
    x=req.get('ticks',req.get('center'))
    panel=[[20,x[1]+a,x[2]+b,520] for a,b in [(0,0),(1,0),(0,-1),(1,-1)]]
    native=read(src/'result.json')['classified']
    if method.startswith('D-'):
        params=[1,level,req['site'],req['length'],req.get('tip',0),req.get('middle_contacts',2),
                req['resistance'],req.get('shared_resistance',86000000),req['middle_scale'],req['distal_scale']]
        # The unmodified S25 replay program reads a fixed block of 33.
        # Complete it with actual disclosed rows. Only the four contrasts are analysed.
        panel.extend([p['ticks'] for p in native if p['ticks'] not in panel][:29])
        require(len(panel)==33,'replay block')
        cmd=[tools/'packet_baselines','test']
    else:
        require(req['synapse_ohms']==[86000000]*4,'nonuniform synapses')
        params=[*req['unit_links'],req['gain'],req['turn_on'],level]
        cmd=[tools/'replay_c18_axon']
    text=''.join(' '.join(map(str,z))+'\n' for z in [params,*panel])
    out=subprocess.check_output(cmd,text=True,input=text,timeout=240)
    facts=[z.split() for z in out.splitlines()[:4]]
    peaks=[float(a[1]) for a in facts]
    target,second,third,both=peaks
    for i in [0,3]:
        q,=[a for a in native if a['ticks']==panel[i]]
        require(int(facts[i][0])==(q['spikes'] or [-1])[0] and abs(q['peak']-peaks[i])<1e-10,
                'native peak or first crossing')
    require(max(second,third)<level<target,'expected single separation')
    expected=second+third-target
    return dict(target=x,threshold=level,peaks=peaks,additive=expected,residual=both-expected,
                target_minus_joint=target-both,threshold_minus_joint=level-both,
                onsets=[int(a[0]) for a in facts],
                stem=[list(map(int,a[2:6])) for a in facts] if method.startswith('A-') else None)


def compare(folder,tools):
    return {s+'/'+m:diagnose(folder,tools,s,m) for s,m in
            [('C20R','D-pair'),('C20R','A-edges'),('C21R','D-early'),('C21','A-route')]}


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
