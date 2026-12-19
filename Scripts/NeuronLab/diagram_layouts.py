"""Audit NM-Neurons layouts and update only X/Y, keeping XML bytes and Z intact.

Run without arguments for a read-only check. --apply is for catalogue maintenance.
"""
import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from lxml import etree

root = Path(__file__).resolve().parents[2]
configs = root/'Bin/Configs'
catalogue = configs/'NeuronLab/catalog.json'
coord_field = re.compile(rb'(<Coord\b[^>]*>)([^<]*)(</Coord>)')
manual = {
    'N02Tree': dict(Pulse500=(0,0), Pulse550=(0,3), Pulse600=(0,6), Pulse650=(0,9),
                    MuxSpaced=(11,7.5), NSpaced=(22,1.5), Spaced=(22,7.5)),
    'N02Six': dict(PGenerator=(0,3.5), NSixA=(13,0), NSixB=(31,0), MuxSixA=(9,7),
                   SixA=(18,7), MuxSixB=(27,7), SixB=(36,7)),
    'N02Long': dict(PGenerator=(0,4), NLongA=(14,0), NLongB=(32,0),
                    CopyLongA=(0,10), MuxLongA=(9,8), LongA=(18,8),
                    CopyLongB=(18,4), MuxLongB=(27,8), LongB=(36,8)),
    'N05Return': dict(PGenerator=(0,3.5), NMotor=(11,0), NRenshaw=(22,0), Motor=(11,7), Renshaw=(22,7)),
}

def close(a,b):
    return abs(a[0]-b[0])<7.15 and abs(a[1]-b[1])<2.45

def overlaps(xy):
    points=list(xy.values())
    return any(close(p,q) for i,p in enumerate(points) for q in points[:i])

def layout(name, path, old):
    if len(old)<2:
        return old
    xs,ys=zip(*old.values())
    spread=max(ys)-min(ys)
    if not path and name in manual and set(manual[name])==set(old):
        return manual[name]
    if not overlaps(old) and (len(old)>10 or (spread<=14 and max(xs)-min(xs)<=39)):
        return old
    # Keep stimulus, model and recorder columns in the same order.
    result={}
    if not path and name.startswith('Fig') and 'Recorder' in old:
        mid=(len(old)-3)*1.5
        result={'PGenerator':(0,mid),'Recorder':(22,mid)}
        result.update({k:(11,i*3) for i,k in enumerate(k for k in old if k not in result)})
    elif not path and name.startswith('Cable') and 'PGenerator' in old:
        cells=[k for k in old if k!='PGenerator']
        rows=min(6,len(cells))
        result['PGenerator']=(0,(rows-1)*1.45)
        for i,k in enumerate(cells):
            result[k]=(10+9*(i//rows),2.9*(i%rows))
    elif 'ExcChannel' in old and any('Synapse' in k for k in old):
        y=0
        for sign in ['Exc','Inh']:
            syn=[k for k in old if k.startswith(sign+'Synapse')]
            channel=sign+'Channel'
            for i,k in enumerate(syn):
                result[k]=(9*(i//6),y+2.7*(i%6))
            if channel in old:
                result[channel]=(11+9*(max(len(syn)-1,0)//6),y+1.35*max(0,min(6,len(syn))-1))
            y+=max(1,min(6,len(syn)))*2.7+.3
    elif 'LTZone' in old and 'Soma1' in old:
        branches=sorted([k for k in old if k.startswith('Dendrite')],key=lambda k:[int(i) for i in re.findall(r'\d+',k)], reverse=True)
        soma=[k for k in old if k.startswith('Soma')]
        for i,k in enumerate(branches):
            result[k]=(8.5*(i%5),4+3.5*(i//5))
        x=8.5*min(5,len(branches))
        result['LTZone']=(x,0)
        if 'PosGenerator' in old:
            result['PosGenerator']=(x-12,0)
        if 'NegGenerator' in old:
            result['NegGenerator']=(x-12,8)
        for i,k in enumerate(soma):
            result[k]=(x+8.5*(i%2),4+3.5*(i//2))
    if set(result)!=set(old) or overlaps(result):
        result={}
        # Cluster near-equal X from legacy floating point saves.
        groups=[]
        for k in sorted(old,key=lambda k:old[k][0]):
            if not groups or old[k][0]-old[groups[-1][0]][0]>2.5:
                groups.append([])
            groups[-1].append(k)
        x=0
        for group in groups:
            for i,k in enumerate(sorted(group,key=lambda k:old[k][1])):
                result[k]=(x+9*(i//6),3*(i%6)-(min(6,len(group))-1)*1.5+8)
            x+=10+9*((len(group)-1)//6)
    assert set(result)==set(old) and not overlaps(result),(name,path,result)
    return result

def changes(raw,name):
    tree=etree.fromstring(raw,etree.XMLParser(encoding='windows-1251'))
    coords=list(tree.iter('Coord'))
    indices={e:i for i,e in enumerate(coords)}
    result={}
    def walk(owner,path):
        group=owner.find('Components')
        if group is None:
            return
        fields={c.tag:c.find('Parameters/Coord') for c in group}
        old={k:tuple(map(float,v.text.split()[:2])) for k,v in fields.items()}
        updated=layout(name,path,old)
        for c in group:
            k=c.tag
            if updated[k]!=old[k]:
                result[indices[fields[k]]]=updated[k]
            walk(c,path+'.'+k)
    walk(tree.find('Model'),'')
    assert len(coords)==len(coord_field.findall(raw))
    return result

def apply(raw,patch):
    index=iter(range(len(coord_field.findall(raw))))
    def repl(match):
        i=next(index)
        if i not in patch:
            return match.group()
        x,y=patch[i]
        z=match.group(2).split()[2]
        return match.group(1)+f'{x:g} {y:g} '.encode()+z+match.group(3)
    return coord_field.sub(repl,raw)

def main(write=False):
    catalog=catalogue.read_text(encoding="utf-8")
    totals=Counter()
    pending=[]
    for entry in json.loads(catalog)['projects']:
        key=entry['name']
        folder=(configs/'SpikeSamples/NM-Neurons'/entry['path']).parent
        files=[next(folder.glob(pattern)) for pattern in ['Model*.xml','Parameters*.xml']]
        result=[]
        for f in files:
            raw=f.read_bytes()
            patch=changes(raw,key)
            result.append((f,patch,apply(raw,patch)))
        if not result[0][1] and not result[1][1]:
            continue
        model,patch,raw=result[0]
        assert patch==result[1][1],key
        totals[key]=len(patch)
        oldhash=hashlib.sha256(model.read_bytes()).hexdigest()
        assert oldhash==entry['source'],key
        catalog=catalog.replace(oldhash,hashlib.sha256(raw).hexdigest())
        pending.extend(result)
    if write:
        for f,_,content in pending:
            f.write_bytes(content)
        catalogue.write_bytes(catalog.encode("utf-8"))
    print(len(totals),'configurations,',sum(totals.values()),'coordinate changes')
    return bool(totals)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    raise SystemExit(int(main(args.apply) and not args.apply))
