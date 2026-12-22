"""Verify PulseLib history teaching runs, threshold controls, and paired stream inputs."""
import csv
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.check_parameters import (read,saved,network,verify,replay,table,
                                                 properties,design,require)
from TimeLearner.limits.history_panel import point
from TimeLearner.limits.protocol import UNGRADED
from TimeLearner.packet_project_worker import sha


def results(folder):
    with (folder/'results.csv').open(encoding='utf-8-sig') as source:
        return list(csv.DictReader(source,delimiter=';'))


def categorize(folder,case,policy):
    plan=read(folder/'mixed.json')
    x=read(folder/'mixed'/(policy+'.json'))
    y=read(folder/'mixed/embedded.json')
    require(x['events']==y['events'],'two output records for one stream')
    actual=x['actual']
    alternative={s for e,s in y['actual']['pairs']}
    planted={r[-1] for r in plan['planned']}
    empty=[e for e in planted if e not in y['valid']]
    grey=[r['end'] for r in x['truth'] if r['label']==UNGRADED]
    times=plan['kept']
    common=dict(case=case,policy=policy,design=sha(folder/'mixed.json'))
    rows=[]
    for s in actual['extra']:
        # Temporal coincidence only. Several flags may be true at once.
        flags=dict(repeat=s in x['repeat'],insertion=policy=='whole' and s in alternative,
                   grey=any(0<=s-t<=500 for t in grey),early=any(0<t-s<=500 for t in x['valid']),
                   interrupted=any(0<=s-t<=500 for t in empty))
        rows.append(dict(**common,event=s,kind='extra',**flags,other=not any(flags.values())))
    for e in x['valid']:
        prev=[t for t in times if t<e-500]
        before=e-500-prev[-1] if prev else ''
        extra=sum(e-500<t<e for t in times)-2
        rows.append(dict(**common,event=e,kind='miss' if e in actual['missed'] else 'hit',
                         gap=before,inside=extra,planted=e in planted))
    return rows


def audit(root,dest):
    stages=[]
    flows=[]
    history=[]
    links=[]
    source=[]
    views=[]
    counter=[]
    inputs={}
    def append(folder,tag,case,mode):
        key=sha(folder/'mixed.json')
        require(key==inputs.setdefault((case[1:],mode),key),'different stream')
        for r in results(folder):
            if r.get('case') and r['case']!='mixed':
                continue
            policy=r['policy']
            require(r['design']==key,'changed input hash')
            x=read(folder/'mixed'/(policy+'.json'))
            n=len(x['valid'])
            miss=len(x['actual']['missed'])
            extra=len(x['actual']['extra'])
            require((n,miss,extra)==tuple(int(r[k]) for k in ('actual','miss','extra')),'counts')
            flows.append(dict(case=case,variant=tag,policy=policy,panel=mode,n=n,hit=n-miss,miss=miss,
                              extra=extra,rate=extra/20,median_ms=r.get('median_ms',''),
                              recorded=folder.name,design=key,graph=r['graph'],recording=r['recording']))
            if tag=='original':
                links.extend(categorize(folder,case,policy))
    for node,case in [(4,'A23'),(17,'D23'),(12,'A27'),(11,'D27')]:
        base=root/('n'+str(node))
        d=base/'parents'/case
        fit=verify(d)
        require(fit['success'],'original failed')
        for stage in ['start','middle']+(['half','right'] if case=='A23' else []):
            folder=base/('history-'+case+'-'+stage)
            replay('history_probe',d,folder,fit['binary'],'--stage',stage)
            history.extend(results(folder))
        graph={}
        for arm in ['original','threshold1','history1','historyRC1']:
            p=d if arm=='original' else base/'past'/(case+'-'+arm)
            f=verify(p)
            require(f['success'] and f['target']==fit['target'] and f['rule']==fit['rule']
                    and f['method']==fit['method'],'changed assignment')
            m=saved(p)
            c=read(p/'job.json')['calibration']
            if p!=d:
                ext=c['continuation']
                require(ext['model']==saved(d) and ext['source']==properties(d/'project')['PacketCalibration']
                        and ext['mode']+'1'==arm and ext['penalty']==1,'origin')
                for i,stage in enumerate(m['passes']):
                    for r in stage['fragments']:
                        views.append(dict(case=case,variant=arm,epoch=i,selected=i==m['selected'],
                                          purpose=stage['purpose'],**r))
                    if i==0:
                        for a,b in zip(stage['observations'],fit['observations']):
                            require(a['source']==b['ticks'] and all(abs(a[k]-b[k])<1e-10
                                    for k in ('early','late','tail')),'isolated parent not reproduced')
                r=m['passes'][m['selected']]
                score=point(m['bounds']['low'],m['bounds']['high'],r['fragments'],1,True)
                require(m['threshold']==score[2],'calibration mismatch')
            stages.append(dict(case=case,variant=arm,theta=m['threshold'],low=m['bounds']['low'],
                               high=m['bounds']['high'],node=node,binary=f['binary'],model=f['model'],
                               cpu=read(p/'project/usage.json')['cpu'],wall=f['wall'],
                               selected=m.get('selected'),request=m['request']))
            folder=base/('transfer-'+p.name)
            graph[p.name]=network(p)
            if folder.exists():
                replay('stream_trial',p,folder,f['binary'],'--seconds','20','--modes','mixed','--seed','22123011')
                source.append((p.name,folder))
            else:
                found=[v for title,v in source if title in graph and graph[title]==graph[p.name]]
                require(found,'no equivalent physical stream for '+p.name)
                folder=found[0]
            append(folder,arm,case,'open')
        if case=='A23':
            p=base/'past/A23-threshold1'
            binary=verify(p)['binary']
            for n,mode,seed in [(4,'open',22123011),(12,'repeat',22123029)]:
                target=root/('n'+str(n))
                if mode=='repeat':
                    folder=target/'repeat-A23-threshold1'
                    replay('stream_trial',p,folder,binary,'--seconds','20','--modes','mixed','--seed',str(seed))
                    append(folder,'threshold1',case,mode)
                ref=folder if mode=='repeat' else base/'transfer-A23'
                edited=target/'deleted-A23-threshold1'
                replay('remove_predecessor',p,edited,binary,'--reference',ref)
                counter.extend(results(edited))
                folder=target/'contrast-A23-threshold1'
                replay('history_cost',p,folder,binary,'--seed',str(seed))
                append(folder,'relaxed',case,mode)
    from TimeLearner.limits.check_relocation import audit as relocate
    move=relocate(root/'move',verify(root/'move/paired/L09DT3-single40')['binary'])
    dest.mkdir()
    for name,rows in [('relocation',move),('models',stages),('streams',flows),('history',history),
                      ('matching',links),('fragments',views),('counterfactual',counter)]:
        table(dest/(name+'.csv'),rows)
        print(name,len(rows))


if __name__=='__main__':
    audit(*map(Path,sys.argv[1:]))
