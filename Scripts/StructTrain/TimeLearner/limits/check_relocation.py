"""Paired physical confirmation of every changed decision in the L09 relocation control."""
import argparse
import gzip
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.check_parameters import read,require,verify,saved,network,table,replay
from TimeLearner.limits.transfer_trial import plain
from TimeLearner.limits.protocol import classify,NO


def negatives(p,g):
    f=verify(p)
    s=read(g/'summary.json')
    require(f['target']==[20,182,478,520] and f['rule']=='tolerant' and
            s['model']==f['model'] and s['threshold']==f['threshold'],'different target or model')
    with gzip.open(g/'peaks.gz','rt') as stream:
        return {(int(i),int(j)) for i,j,*v,k in map(str.split,stream)
                if classify(f['target'],[20,int(i),int(j),520],f['rule'])[1]==NO
                and max(map(float,v))>=f['threshold']}


def audit(root,binary,exe=None):
    names=['L09DT3-single40','L09DT3-joint20']
    a,b=[root/'paired'/x for x in names]
    x,y=[saved(p) for p in (a,b)]
    geom=lambda q:{k:v for k,v in q['request'].items() if k not in ('receiver_scales','contact_ohms')}
    require(x['origin']==y['origin'] and geom(x)==geom(y) and x['request']==geom(x)
            and x['request']['length']==85 and x['request']['site']==14,'different geometry')
    pa,la=network(a)
    pb,lb=network(b)
    require(la==lb and pa.keys()==pb.keys(),'changed connections')
    delta=[key for key,v in pa.items() if pb[key]!=v]
    require(len(delta)==5 and all(s.endswith(('.Resistance','.Capacity','.LTZone.Threshold'))
                                  for s in delta),'unexpected changes')
    if not exe:
        replay('reopen_pair',a,root/('cold-'+a.name),verify(a)['binary'])
        for p in [a,b]:
            grid=root/'map-paired'/p.name
            replay('fixed_grid',p,grid)
            replay('grid_probe',p,grid,root/'confirm-paired'/p.name)
    sets=[negatives(root/'paired'/x,root/'map-paired'/x) for x in names]
    changes=sorted(sets[0]^sets[1])
    require(0<len(changes)<=12,'unexpected number of contrasts')
    rows=[]
    for p,predicted in zip([a,b],sets):
        opt=argparse.Namespace(source=p,output=root/('decision-'+p.name),exe=exe,loader=[],
                               binary_sha=binary,jobs=3)
        f,traces=plain(opt,lambda fit:[(f'p{i}_{j}',[20,i,j,520]) for i,j in changes])
        for r,v in traces.values():
            q=tuple(r['ticks'][1:3])
            require(bool(r['events'])==(q in predicted),'unconfirmed decision')
            rows.append(dict(arm=p.name,t2=q[0],t3=q[1],events=r['events'],theta=f['threshold'],
                             total=len(predicted),recording=r['recording'],graph=r['graph'],binary=binary))
    return rows


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('binary')
    p.add_argument('--exe',type=Path)
    args=p.parse_args()
    for r in audit(args.folder,args.binary,args.exe):
        print(r['arm'],r['t2'],r['t3'],r['events'])
