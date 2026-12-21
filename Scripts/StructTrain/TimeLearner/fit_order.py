"""Descriptive comparison of two orders for fitting, separated from first attempts."""
from pathlib import Path
import json
import sys
import csv
from .packet_family_study import require, read, sha, digest, sealed
from .matched_settings import parameters
from .fixed_layout import layout
from .compare_c16 import groups


def signature(x):
    """Report changed physical settings separately from the receiver threshold."""
    if 'unit_links' in x:
        return dict(units=sum(x['unit_links']),synapses=4,
                    rc=sum(z!=86000000 for z in x['synapse_ohms']),
                    stem=int(x['gain']!=2.1598832842500046)+int(x['turn_on']!=.019279869369902336))
    if x['resistance']==344000000:
        end,sites=layout(x)
        return dict(units=end,synapses=len(sites),rc=0,stem=0)
    require(not x.get('tip'),'unexpected extension')
    return dict(units=x['length'],synapses=2+x.get('middle_contacts',2),stem=0,
                rc=sum((x['resistance']!=86000000,x.get('shared_resistance',86000000)!=86000000,
                        x['middle_scale']!=1,x['distal_scale']!=1)))


def solution(base,study,path):
    f=base/path
    tr=read(f/'training.json')
    require(not tr['error'] and tr['windows']==51 and sealed(f.parent)==study,'allocation '+path)
    m=json.loads(tr['model'])
    q=m['request']
    require(q.get('center',q.get('ticks'))==list(study[1].target.ticks)
            and tr['proof']['threshold']==m['threshold'],'fit '+path)
    physical={k:v for k,v in q.items() if k not in ('ticks','center','threshold')}
    return dict(source=path,threshold=m['threshold'],graph=tr['proof']['graph'],
                settings=digest(physical),**signature(q)),q


def attach(base,study,entry):
    if not entry or 'source' not in entry:return
    f=base/entry['source']
    tr=read(f/'training.json')
    r=read(f/'result.json')
    rows=r['classified']
    groups(rows)
    require(r['cold_equal'] and r['complete'] and r['admission']==digest(tr['proof'])
            and r['protocol']==study[0]['design'] and r['graph']==entry['graph']
            and [x['ticks'] for x in rows]==[list(z.ticks) for z in study[1].test],
            'changed source '+entry['source'])
    pos,=[x for x in rows if x['kind']=='target']
    require(pos['spikes']==r['target']['spikes'] and
            sum(bool(x['spikes']) for x in rows if x!=pos)==r['false_positives'],'verdict')
    entry.update(onsets=pos['spikes'],fp=r['false_positives'],record=sha(f/'result.json'))


def fixed(base,study,k,p):
    if 'accepted' not in p:
        require(p['refused'] in ('training gap','packet_fixed_geometry'),'calibration failure')
        return None
    h=float(p['accepted'])
    mode=p['selected']
    if k in ('C18','C19'):
        require(mode==18 and len(p['placement'])==4,'unmeasured signed solution')
        return dict(mode=mode,threshold=h,synapses=12,rc=0,stem=0,missing='no matching project')
    if k=='C25':
        a,q=solution(base,study,'D421/C25/D-fixed')
        require(read(base/'D421/summary.json')['stages'][k]['equal']==dict(cold=1,train=51),'equivalence')
        require(p['unsplit']==[q['site'],q['length']] and q['branch_counts']==[0,4,4,4]
                and abs(a['threshold']-h)<1e-12,'unsplit')
        a.pop('source')
        return dict(a,mode=mode,missing='same conductance, different synapse count')
    path={'C21':'D341/C21/D-split','C22':'D341/C22/D-split','C23':'C23/D-split',
          'S25-N':'D341/S25-N/D-split','C29':'D415/C29/D-translate','C30':'D424/C30/D-displaced',
          'C27':'D427/C27/D-displaced','C31':'C31/D-displaced'}[k]
    a,q=solution(base,study,path)
    require(a['synapses']==12 and abs(a['threshold']-h)<1e-12,'structural model')
    if mode==9:
        i,j,x,y=map(int,p['position'].split())
        expected=[1]*4+[i]*3+[i+x]+[j]*3+[j+y]
        require(sorted(layout(q)[1])==sorted(expected),'single move '+k)
    elif mode==18:
        require(p['placement']==[q['length'],q['site'],q['tip_quarters'],q['middle_quarters']],'two moves')
    else:
        loc=[q['site'],q['length'],q['direction'],q['moved']]
        if mode==16:loc.append(q['middle_moved'])
        require(mode in (14,16) and p['layout']==loc,'transfer')
    return dict(a,mode=mode)


def paired(base,k,old,match,earlier,forecasts):
    folder='S25/S25-N' if k=='S25-N' else k
    study=sealed(base/folder)
    rows={}
    for m in ['D-S','D-RC','A-S','A-RC']:
        p=folder+'/'+m
        t=read(base/p/'training.json')
        if t['error']:
            require(not (base/p/'result.json').exists(),'failed model')
            rows[m]=None
        else:
            rows[m]=solution(base,study,p)[0]
    for fam,method in [('D','staged'),('A','coupled')]:
        if k not in old:
            p=folder+'/'+fam+'-'+method
            fit=read(base/p/'training.json')
            require(not fit['error'] or 'released' not in fit,'admission')
            if fit['error']:
                rows[method]=None
                continue
            entry,q=solution(base,study,p)
            entry['mode']=json.loads(fit['model']).get('selected_baseline',8)
        else:
            x=old[k][fam]
            if 'error' in x:
                rows[method]=None
                continue
            p=match[k][fam]['path']
            if k=='S25-N' and fam=='A':p='C16R2/S25-NR/A-coupled'
            entry,q=solution(base,study,p)
            entry['mode']=x['stage']
            require(abs(entry['threshold']-x['threshold'])<1e-12 and
                    parameters(fam,q,x['settings']),'prior fit '+p)
        if k in earlier:
            s=earlier[k][method]
            require(abs(s['threshold']-entry['threshold'])<1e-12 and
                    (fam=='D' or s['paths']==q['unit_links']),'link or level')
        rows[method]=entry
    if k=='C31':
        p=read(base/k/'prediction.json')['D-displaced']
        require(('accepted' in p)==(not read(base/k/'D-displaced/training.json')['error']),'C31 fit')
    else:
        p=forecasts[k]
    rows['fixed']=fixed(base,study,k,p)
    rows['structural_first']=rows['fixed'] or rows['staged']
    rows['with_stem']=rows['coupled']
    if not rows['coupled']:
        require(k=='C20' and old[k]['A']['collision'] and earlier[k]['coupled']['training']==0,
                'no alternate without collision')
        item,q=solution(base,study,'C20R/A-edges')
        from .packet_project_reader import observation
        f=base/'C21/open/A-C20/A-C20-train'
        points,m,_,_=observation(f,f.with_suffix('.json'))
        require(len(points)==51 and m['request']==q and item['stem']==2 and m['collision']
                and m['threshold']==item['threshold'],'different control setting')
        rows['with_stem']=dict(item,mode=7)
    for m,z in rows.items():
        if m not in ('structural_first','with_stem') or (m=='with_stem' and not rows['coupled']):
            attach(base,study,z)
    return rows


def summary(data):
    out={}
    for m in next(iter(data.values())):
        fitted={k:d[m] for k,d in data.items() if d[m]}
        measured={k:v for k,v in fitted.items() if 'record' in v}
        pure=[k for k,v in fitted.items() if v['rc']==v['stem']==0]
        out[m]=dict(admitted=len(fitted),pure=pure,parameters=sum(t['rc'] for t in fitted.values()),
                    changed=[k for k in fitted if k not in pure],stem=sum(v['stem'] for v in fitted.values()),
                    absent=[k for k in data if k not in fitted],synapses=sum(v['synapses'] for v in fitted.values()),
                    matched=len(measured),missing=[k for k in fitted if k not in measured],
                    mistakes=[k for k,v in measured.items() if v['fp'] or len(v['onsets'])!=1 or v['onsets'][0]<520])
    return out


def difference(data,a,b):
    common=[k for k,q in data.items() if q[a] and q[b]]
    observed=[k for k in common if all('record' in data[k][m] for m in (a,b))]
    def count(m,x):return sum(data[k][m][x] for k in common)
    def errors(m):return sum(data[k][m]['fp'] for k in observed)
    return dict(common=common,left_only=[k for k,q in data.items() if q[a] and not q[b]],
                right_only=[k for k,q in data.items() if q[b] and not q[a]],
                rc=[count(m,'rc') for m in (a,b)],stem=[count(m,'stem') for m in (a,b)],
                synapses=[count(m,'synapses') for m in (a,b)],observed=observed,fp=[errors(a),errors(b)],
                settings_changed=[k for k in common if data[k][a].get('settings') and data[k][b].get('settings')
                                  and data[k][a]['settings']!=data[k][b]['settings']],
                shifts={k:[data[k][a]['onsets'],data[k][b]['onsets']] for k in observed
                        if data[k][a]['onsets']!=data[k][b]['onsets']})


def evaluate(base,last):
    old=read(base/'C16R2/coverage.json')
    match=read(base/'C16R2/matched.json')
    earlier=read(base/'D419/summary.json')
    forecasts=read(base/'D424/forecast.json')
    require(last in (30,31),'audit boundary')
    names=['S25-N']+['C'+str(i) for i in range(16,last+1) if i!=28]
    data={k:paired(base,k,old,match,earlier,forecasts) for k in names}
    comparisons=[('staged','structural_first'),('fixed','staged'),('fixed','coupled'),
                 ('D-S','fixed'),('D-RC','fixed'),('A-S','coupled'),('A-RC','coupled'),
                 ('coupled','with_stem'),('structural_first','with_stem')]
    return dict(known=data,summary=summary(data),
                paired={a+' vs '+b:difference(data,a,b) for a,b in comparisons})


def report(study,tmp):
    keys=['source','mode','units','synapses','rc','stem','threshold','onsets','fp','missing','settings','graph','record']
    with (tmp/'matched.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';')
        writer.writerow(['task','method','fit',*keys])
        for k,r in study['known'].items():
            for m,q in r.items():
                writer.writerow([k,m,int(bool(q)),*((q or {}).get(t) for t in keys)])


if __name__=='__main__':
    data=evaluate(Path(sys.argv[1]),31)
    report(data,Path(sys.argv[2]))
    print(json.dumps(data,allow_nan=False,indent=2,sort_keys=True))
