"""Retrospective check of the C22 diagnostic on two completed experiments."""
import json
from pathlib import Path
import subprocess
import sys
from .packet_family_study import require, read


def review(root,tmp):
    mixed=read(root/'C21R/mixed.json')
    result={}
    for key,ref in mixed.items():
        src=root/key
        method=src.name
        m=json.loads(read(src/'training.json')['model'])
        x=m['request']
        stem=method.startswith('A')
        fields=[*ref['target'],m['threshold'],int(not stem)]
        if stem:
            fields.extend([*x['unit_links'],*x['synapse_ohms'],x['gain'],x['turn_on']])
        else:
            fields.extend([x['site'],x['length'],x.get('tip',0),x.get('middle_contacts',2),
                           x['resistance'],x.get('shared_resistance',86000000),
                           x['middle_scale'],x['distal_scale']])
        text=' '.join(map(str,fields))+'\n'
        out=subprocess.check_output([tmp/'predict_opposite'],input=text,text=True,timeout=240)
        y,u,v,f,g,level=map(float,out.split())
        require(abs(y-ref['peaks'][0])<1e-12 and level==m['threshold'],'different model')
        obs=read(src/'result.json')['classified']
        example=[]
        for dx,z in [(1,f),(-1,g)]:
            p=list(ref['target'])
            p[1]+=dx
            p[2]-=dx
            row,=[r for r in obs if r['ticks']==p]
            example.append(dict(dx=dx,estimate=z,estimated_spike=z>=level,
                                recorded_spike=bool(row['spikes']),peak=row['peak']))
        result[key]=dict(target=y,threshold=level,mixed_aligned=[u,v],opposite=example)
    return result


if __name__=='__main__':
    print(json.dumps(review(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
