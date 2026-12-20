"""Re-read raw native observations and summarise three paired S25 tasks.

Run on the reader from a directory with S25, C14R and C15. The archive
includes no trained substitute for a failed learner.
"""
import csv
import json
from pathlib import Path
import sys
from .packet_family_study import PHASES, read, training, score, sealed, observation, properties, sha
from .common_temporal_comparison import require, digest
from .common_temporal_allocation import contrast_group, training_controls, early_probes, middle_controls


def verify_compatibility(root):
    for method in ('A','D'):
        m=method+'-old'
        new=root/'compat'/m/(m+'-cold')
        old=root.parent/'C15/projects'/(method+'-cold')
        x,b,_,g=observation(new,new.with_suffix('.json'))
        y,d,_,h=observation(old,old.with_suffix('.json'))
        require(g==h and b==d and x[0].output==y[0].output and x[0].potential==y[0].potential,
                'legacy model changed')
    bad=root/'compat/A-wrong/A-wrong-cold'
    require(properties(bad)['PacketError']=='packet_model_mismatch' and
            properties(bad)['PacketWindows']=='0','wrong family not rejected')


def native(folder,m):
    r=training(folder,m)
    old=read(folder/m/'training.json')
    require(digest(r)==digest({k:v for k,v in old.items() if k!='released'}),'training record')
    ev=r['evidence']
    item=dict(training_windows=r['windows'],error=r['error'],train_wall=r['wall'],train_cpu=r['cpu'],
              observed=0,fp=None)
    if 'edits' in ev and m!='D-RC':
        item['accepted_local_edits']=ev['edits']
    if 'first_edges' in ev:
        x=ev['first_edges']
        item.update(stem=x[0],active=x[2],paths=x[3:],
                    active_lags=[j-i for i,j in zip(x[1],x[2])])
    if 'stability' in ev:
        item['training_gap']=ev['stability']['high']-ev['stability']['low']
    if r['error']:
        require('released' not in old and not (folder/m/'result.json').exists()
                and all(not (folder/m/(m+'-'+p+'.json')).exists() for p in PHASES),'failed release')
        if 'pair' in r:item.update(pair=r['pair'],request=ev['request'])
        return item, []
    q=score(folder,m)
    require(digest(q)==digest(read(folder/m/'result.json')),'test replay')
    model=json.loads(r['model'])
    # getrusage is measured in microseconds. Python 3.12 changed float sum().
    # Accumulate integral readings so that even the JSON agrees across nodes.
    cpu_us=sum(round(x['cpu']*1_000_000) for x in [r,*q['costs']])
    item.update(model=model,request=model['request'],graph=q['graph'],cpu=cpu_us/1_000_000)
    return item,q['classified']


def archived(folder, m, design):
    old=folder.parent.parent/folder.name
    summary=read(old/'reader/comparison.json')
    require(summary['design']==read(folder/'experiment.json')['design'],'old split')
    v=summary[m[0]]
    q=read(old/('reader/'+m[0]+'-result.json'))
    require(q['cold_equal'] and q['false_positives']==v['false_positives'] and
            v['model']==read(old/('reader/'+m[0]+'-model.json')),'archive disagreement')
    item=dict(training_windows=51,train_wall=v['costs']['train']['wall'],
              train_cpu=v['costs']['train']['cpu'],cpu=v['cpu'],error='',
              model=v['model'],request=v['model']['request'],graph=q['graph'],
              archive_sha=sha(old/'reader/comparison.json'))
    return item,[dict(ticks=p.ticks,kind=contrast_group(design.target,p),spikes=z['spikes'],
                      peak=max(z['before'],z['after'])) for p,z in zip(design.test,q['observed'])]


def verify_history(root):
    c,d,h=sealed(root/'C15')
    dev=read(root/'C15/sealed/allocation.json')['declaration']
    n,x,past=sealed(root/'S25-N')
    reg=read(root/'S25-N/declaration.json')
    ticks=d.target.ticks
    expected=list(dict.fromkeys([*h,*d.calibration,*d.test,*training_controls(ticks),
                                  *early_probes(ticks),*middle_controls(ticks)]))
    require(tuple(expected)==past and reg['previous_design']==c['design']
            and reg['distant_from']==dev['distant_from']+[list(ticks)]
            and reg['history']==digest([q.identities(historical=True) for q in expected])
            and digest(reg)==n['declaration'] and reg['name']=='S25-N'
            and reg['binary']==read(root/'S25-N/experiment.json')['binary'],'test history')
    require(not set(x.calibration+x.test).intersection(expected),'reused stimulus')


def compare(root):
    verify_history(root)
    verify_compatibility(root)
    table=[]
    summary={}
    for task in ('C14R','C15','S25-N'):
        folder=root/task
        c,d,h=sealed(folder)
        arms={}
        rows=[dict(case=task,slot=i,kind=contrast_group(d.target,p),ticks=' '.join(map(str,p.ticks)))
              for i,p in enumerate(d.test)]
        observed={}
        for m in ['D-S','D-RC','D-full','A-S','A-RC','A-full']:
            historical=task!='S25-N' and m.endswith('full')
            r,records=archived(folder,m,d) if historical else native(folder,m)
            arms[m]=r
            r['historical']=historical
            if records:
                require([tuple(z['ticks']) for z in records]==[p.ticks for p in d.test],'pairing')
                target,=[z for z in records if z['kind']=='target']
                neg=[z for z in records if z['kind']!='target']
                require(len(records)==33 and len(neg)==32,'readout size')
                best=max(neg,key=lambda z:z['peak'])
                level=r['model']['threshold']
                r.update(observed=33,onsets=target['spikes'],cold=True,threshold=level,
                         fp=sum(bool(z['spikes']) for z in neg),
                         fp_inputs=[z['ticks'] for z in neg if z['spikes']],
                         closest=best['ticks'],minimum_percent=100*(1-best['peak']/level),
                         target_percent=100*(r['model']['late_max']/level-1))
                r['training_gap']=r['model']['stability']['high']-r['model']['stability']['low']
                r['latency_ms']=[(t-d.target.ticks[-1])/20. for t in target['spikes']]
                observed[m]=[z['spikes'] for z in records]
            for i,row in enumerate(rows):
                row[m]='refused' if not records else json.dumps(records[i]['spikes'])
                row[m+' peak']=records[i]['peak'] if records else ''
        for m,response in observed.items():
            ref=m[0]+'-full'
            if ref in observed:
                arms[m]['decision_changes']=[d.test[i].ticks for i,v in enumerate(response)
                                             if bool(v)!=bool(observed[ref][i])]
                arms[m]['different_from_full']=[d.test[i].ticks for i,v in enumerate(response)
                                                if v!=observed[ref][i]]
        table.extend(rows)
        summary[task]=dict(target=d.target.ticks,design=c['design'],excluded=len(h),results=arms)
    return summary,table


def export_summary(summary, path):
    titles=('Задача','Статус задачи','Метод','Источник','Учебных окон','Обучение',
            'Разряды на цели, такты','От четвертого импульса, мс','Ложных ответов',
            'Помех','Отличий в решении от текущего варианта','Порог',
            'Превышение порога на цели, %','До порога на сильнейшей помехе, %',
            'Разность учебных максимумов','Время этапа обучения, с',
            'Процессорное время этапа обучения, с','Процессорное время полного цикла, с')
    def decimal(x):
        return '' if x is None else format(x,'.10g').replace('.',',')
    def series(v):
        return ', '.join(map(decimal,v))
    with open(path,'x',newline='',encoding='utf-8-sig') as file:
        writer=csv.writer(file,delimiter=';')
        writer.writerow(titles)
        for task,group in summary.items():
            for m,r in group['results'].items():
                row=[task,'Новая' if task=='S25-N' else 'Известная',m,
                     'Архив' if r['historical'] else 'S25',r['training_windows'],r['error'] or 'Завершено',
                     series(r.get('onsets',[])),series(r.get('latency_ms',[])),r['fp'],
                     r['observed']-1 if r['observed'] else '',
                     len(r['decision_changes']) if 'decision_changes' in r else '']
                row.extend(decimal(r.get(key)) for key in ('threshold','target_percent','minimum_percent',
                           'training_gap','train_wall','train_cpu','cpu'))
                require(len(row)==len(titles),'columns')
                writer.writerow(row)


def main():
    root=Path(sys.argv[1])
    summary,table=compare(root)
    with open(sys.argv[2],'x',newline='',encoding='utf-8-sig') as file:
        writer=csv.DictWriter(file,fieldnames=table[0],delimiter=';')
        writer.writeheader()
        writer.writerows(table)
    export_summary(summary,Path(sys.argv[2]).with_name('comparison.csv'))
    print(json.dumps(summary,ensure_ascii=False,sort_keys=True,allow_nan=False))


if __name__ == '__main__':
    main()
