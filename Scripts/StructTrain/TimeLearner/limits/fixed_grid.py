"""Development map of first threshold crossings for a single frozen labelled model."""
import argparse
from collections import Counter,defaultdict
import csv
import gzip
import json
import math
from pathlib import Path
import random
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.common_temporal_comparison import require
from TimeLearner.packet_project_worker import sha, write, properties
from TimeLearner.limits.labelled_reader import verify
from TimeLearner.limits.protocol import label_distance, YES, NO


def encode(fit,model):
    r = model['request']
    head = ['M',fit['name'],'family'+str(fit['family']),fit['method'],fit['threshold'],*fit['target'][1:3]]
    if fit['method']=='A':
        tail = [*r['unit_links'],r['gain'],r['turn_on'],*r['synapse_ohms']]
        if 'receiver_scales' in r:
            head[0]='C'
            tail.extend(r['receiver_scales'])
    else:
        s,n = r['site'],r['length']
        end = r.get('tip',n)
        pairs = [(1,1e7/86e6),(s,1e7*r.get('middle_contacts',2)/r['resistance']),
                 (n,1e7/(86e6 if end!=n else r['shared_resistance']))]
        if end!=n:
            pairs.append((end,1e7/86e6))
        if 'extra_contact' in r:
            x = r['extra_contact']
            require(abs(x-s)<=1 and 1<x<n and r['resistance']==86e6 and r['middle_contacts']==1 and
                    'topology' not in r and 'contact_ohms' not in r, 'unsupported extra contact')
            if x==s:
                pairs[1]=(s,2e7/86e6)
            else:
                pairs.append((x,1e7/86e6))
                pairs.sort()
        scales=[(2,s,r['middle_scale']),(s+1,n,r['distal_scale'])]
        if 'contact_ohms' in r:
            require(len(pairs)==len(r['contact_ohms']),'contact resistance count')
            pairs=[(i,1e7*(r.get('middle_contacts',2) if i==s else 1)/ohm)
                   for (i,_),ohm in zip(pairs,r['contact_ohms'])]
        if 'receiver_scales' in r:
            require(len(pairs)==len(r['receiver_scales']) and r['middle_scale']==r['distal_scale']==1,
                    'unexpected electrical controls')
            scales=[(i,i,value) for (i,_),value in zip(pairs,r['receiver_scales'])]
        tail = [end,len(pairs),*(v for pair in pairs for v in pair),len(scales),
                *(v for region in scales for v in region)]
        if 'topology' in r:
            require(r['topology'] in ('soma','fork') and r['middle_contacts']==1 and end>n,
                    'invalid two-path reference')
            head[0] = 'F'
            tail.extend([s,int(r['topology']=='fork')])
    return ' '.join(map(str,head+tail))+'\n'


def evaluate(fit,path):
    theta = fit['threshold']
    t = tuple(fit['target'][1:3])
    observed = {tuple(x['ticks'][1:3]):x for x in fit['observations']}
    error = 0.
    records = {}
    groups = defaultdict(list)
    counts = Counter()
    with gzip.open(path,'rt') as f:
        for i in range(60,441):
            for j in range(i+40,481):
                a,b,e,l,h,k = next(f).split()
                early,late,tail = float(e),float(l),float(h)
                require((i,j)==(int(a),int(b)) and 0<=int(k)<1600 and
                        all(math.isfinite(x) and x>=0 for x in (early,late,tail)),'grid order or values')
                if (i,j) in observed:
                    o = observed[(i,j)]
                    error = max(error,abs(early-o['early']),abs(late-o['late']),abs(tail-o['tail']))
                d = max(abs(t[0]-i),abs(t[1]-j))
                label = label_distance(d,fit['rule'])
                peak = max(early,late,tail)
                first = 'early' if early>=theta else 'hit' if late>=theta else 'late' if tail>=theta else 'silent'
                row = dict(ticks=[20,i,j,520],early=early,late=late,tail=tail,at=int(k),peak=peak,
                           distance=d,label=label,first=first,seen=(i,j) in observed)
                records[i,j] = row
                groups[d].append(row)
                counts[label+'_'+first] += 1
        require(not f.read(),'unexpected rows')
    require(error<=1e-10 and len(records)==72771 and records[t]['first']=='hit','measurement mismatch')
    negatives = [v for v in records.values() if v['label']==NO]
    bad = [v for v in negatives if v['first']!='silent']
    good = [v for v in negatives if v['first']=='silent' and not v['seen']]
    positives = [v for v in records.values() if v['label']==YES]
    low = max(max(v['peak'] for v in negatives),max(v['early'] for v in positives))
    high = min(v['late'] for v in positives)
    chosen = {}
    def pick(name,values,key):
        if values:
            chosen[name] = min(values,key=key)
    chosen['target'] = records[t]
    pick('nearest_false',bad,lambda v:v['distance'])
    pick('strongest_remote',[v for v in negatives if v['distance']>20],lambda v:-v['peak'])
    pick('nearest_rejection',good,lambda v:v['distance'])
    pick('threshold_neighbour',good,lambda v:-v['peak'])
    pick('weakest_positive',positives,lambda v:v['late'])
    pick('strongest_negative',negatives,lambda v:-v['peak'])
    chosen['random'] = random.Random(20261222).choice([v for v in records.values() if not v['seen']])
    summary = dict(source=fit['name'],model=fit['model'],rule=fit['rule'],threshold=theta,
                   observed=len(observed),max_error=error,counts=dict(counts),false=len(bad),
                   negative=len(negatives),positive=len(positives),low=low,high=high,
                   fixed_margin=min(theta-low,high-theta)/theta,chosen=chosen,
                   seen_errors=sum(v['seen'] for v in bad))
    radial = []
    for d,rows in sorted(groups.items()):
        best = max(rows,key=lambda x:x['peak'])
        early = max(rows,key=lambda x:x['early'])
        weak = min(rows,key=lambda x:x['late'])
        radial.append([d,len(rows),rows[0]['label'],sum(x['first']=='hit' for x in rows),
                       sum(x['first']=='early' for x in rows),sum(x['first']=='late' for x in rows),
                       weak['late'],*weak['ticks'][1:3],early['early'],*early['ticks'][1:3],
                       best['peak'],*best['ticks'][1:3]])
    return summary,radial


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--exe',type=Path)
    parser.add_argument('--loader',nargs=2,help='ELF loader and library directory on the worker')
    a = parser.parse_args()
    fit = verify(a.source)
    require(fit['success'],'no frozen classifier')
    model = json.loads(properties(a.source/'project')['PacketModel'])
    line = encode(fit,model)
    root = a.destination
    path = root/'peaks.gz'
    if a.exe:
        root.mkdir()
        (root/'model.txt').write_text(line)
        launch = [a.loader[0],'--library-path',a.loader[1]] if a.loader else []
        result = subprocess.run([*launch,a.exe.resolve()],input=line.encode(),stdout=subprocess.PIPE,timeout=900,check=True)
        with gzip.open(path,'xb') as f:
            f.write(result.stdout)
        write(root/'source.json',dict(exe=sha(a.exe),data=sha(path),model=fit['model']))
    header = json.loads((root/'source.json').read_bytes())
    require(header['data']==sha(path) and header['model']==fit['model']
            and line==(root/'model.txt').read_text(),'grid provenance')
    s,radial = evaluate(fit,path)
    if a.exe:
        write(root/'summary.json',s)
        with (root/'radial.csv').open('x') as out:
            w = csv.writer(out)
            w.writerow('distance total label hit early late min_late a b max_early a b max_all a b'.split())
            w.writerows(radial)
    else:
        require(s==json.loads((root/'summary.json').read_bytes()),'changed summary')
        with (root/'radial.csv').open() as f:
            require(list(csv.reader(f))[1:]==[list(map(str,r)) for r in radial],'distance table changed')
    print(root,s['counts'],s['max_error'],s['fixed_margin'],{k:v['ticks'][1:3] for k,v in s['chosen'].items()})


if __name__=='__main__':
    main()
