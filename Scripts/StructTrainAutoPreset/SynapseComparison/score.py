"""A fixed decision rule for the separate 30-object transfer check."""
from panel import *
from collect import table,statistics
import zipfile

def export():
    obs={}
    with zipfile.ZipFile(out/'panel.zip','w',zipfile.ZIP_DEFLATED) as z:
        lookup={}
        for l,k,m in tasks():
            p=root/f'{l}{k}-{m}-1'
            record=json.loads((p/'scores.json').read_text())
            obs[l,k,m]=record
            ev=(p/'events.csv').read_text().splitlines()
            assert [float(line.split(',')[-1]) for line in ev if line.startswith('window,')]==[100,.0115]*len(panel)
            assert [list(map(float,row.split())) for row in (p/'panel.ini').read_text().splitlines()]==[inputs[x] for x in panel]
            assert set(record)==set(panel)
            assert all(math.isfinite(v['peak']) and v['peak']>0 for v in record.values())
            for name in ['graph.csv','events.csv','result.json','scores.json','panel.ini','Parameters_00.xml']:
                z.write(p/name,p.name+'/'+name)
            lookup[p.name]=sha(p/'wave.csv')
        z.writestr('wave-sha256.json',json.dumps(lookup))
    return obs
def evaluate(obs):
    cells=[];detail=[];summary=[];checks=[]
    data=json.loads((out/'results.json').read_text())
    for l in labels:
        for m in 'AC':
            for k in keys:
                a=next(a for a in data if a['scheme']==l and a['key']==k and a['mode']==m and a['rep']==1)
                if (l,k,m) not in obs:
                    assert m=='C' and a['final']==next(v['final'] for v in data if v['scheme']==l and v['key']==k and v['mode']=='A')
                    obs[l,k,m]=obs[l,k,'A']
                v=obs[l,k,m][k]
                checks.append(dict(scheme=l,mode=m,prototype=k,original_sum=a['neutral']['sum'],panel_sum=v['peak'],
                   relative=v['peak']/a['neutral']['sum']-1,original_spikes=a['working']['spikes'],panel_spikes=v['spikes']))
            for x in panel:
                scores={k:obs[l,k,m][x] for k in keys}
                for k,v in scores.items():
                    cells.append(dict(scheme=l,mode=m,prototype=k,stimulus=x,peak=v['peak'],spikes=v['spikes']))
                firing=[k for k in keys if scores[k]['spikes']]
                groups=set(classes[k] for k in firing)
                best=sorted(keys,key=lambda k:-scores[k]['peak'])
                win=best[0]
                margin=scores[win]['peak']-max(scores[k]['peak'] for k in best if classes[k]!=classes[win])
                pred=classes[win] if margin>0 else 0
                detail.append(dict(scheme=l,mode=m,stimulus=x,subset='prototype' if x in keys else 'additional',
                    actual=classes[x],winner=win,prediction=pred,correct=int(pred==classes[x]),margin=margin,
                    firing=len(firing),active_classes=len(groups),only_correct=int(groups=={classes[x]}),
                    own_cls=int(classes[x] in groups),active=firing))
            for subset in ['prototype','additional']:
                g=[a for a in detail if a['scheme']==l and a['mode']==m and a['subset']==subset]
                confusion=[[sum(a['actual']==c and a['prediction']==j for a in g) for j in (1,2,3)] for c in (1,2,3)]
                summary.append(dict(scheme=l,mode=m,subset=subset,n=len(g),correct=sum(a['correct'] for a in g),
                    confusion=confusion,only_correct=sum(a['only_correct'] for a in g),
                    own_cls=sum(a['own_cls'] for a in g),ambiguous=sum(a['active_classes']>1 for a in g),
                    silent=sum(a['firing']==0 for a in g),median_firing=statistics.median(a['firing'] for a in g),
                    min_margin=min(a['margin'] for a in g)))
    table('responses.csv',cells)
    table('classification.csv',detail)
    table('classification-summary.csv',summary)
    table('diagonal.csv',checks)
    print(max(abs(a['relative']) for a in checks),sum(len(a['panel_spikes'])!=len(a['original_spikes']) for a in checks))
    for l in labels:
        a,c=[[x['prediction'] for x in detail if x['scheme']==l and x['mode']==m and x['subset']=='additional'] for m in 'AC']
        print(l,'changed predictions',sum(i!=j for i,j in zip(a,c)))
if __name__=='__main__':
    if 'archive' in sys.argv:
        obs={}
        with zipfile.ZipFile(out/'panel.zip') as z:
            for l in labels:
                for k in keys:
                    for m in 'AC':
                        name=f'{l}{k}-{m}-1/scores.json'
                        if name in z.namelist():obs[l,k,m]=json.loads(z.read(name))
    else:obs=export()
    evaluate(obs)
