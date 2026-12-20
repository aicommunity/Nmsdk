"""Reproduce the two restricted procedures and compare with S25 on identical inputs."""
import csv
import json
from pathlib import Path
import subprocess
import sys
from .compare_packet_families import native
from .packet_family_study import PHASES, properties, read, require, sealed, sha
from .packet_stem_pairs import evaluate_pairs, decode
from .common_temporal_allocation import contrast_group

CASES={'C15':['D-R','A-if'],'C14R':['D-R','A-if'],'S25-N':['A-if']}
REFERENCE=['D-S','D-RC','D-full','A-S','A-RC','A-full']


def forecast(folder,m,exe):
    x=read(folder/m/(m+'-train.json'))
    txt=''.join(' '.join(map(str,row))+'\n' for row in [x['target'],*x['calibration']])
    proc=subprocess.run([exe,m],input=txt,text=True,capture_output=True,timeout=240)
    require(proc.returncode in (0,2),'forecast')
    actual=dict(line.split(' ',1) for line in proc.stdout.splitlines())
    before=read(folder.parent/'fit'/(folder.name+'-'+m+'.json'))
    require(actual==before==read(folder/'prediction.json')[m],'changed training prediction')
    return actual


def freeze_lines(folder,m,r,records):
    x=r['request']
    lines=[[m[0],r['model']['threshold']]]
    if m=='D-R':
        lines[0].extend([x['site'],x['length'],x.get('middle_contacts',2),
                         x['resistance'],x['shared_resistance']])
        lines.extend(z['ticks'] for z in records)
    else:
        lines[0].extend([*x['unit_links'],x['gain'],x['turn_on']])
        starts=[]
        for phase in PHASES:
            p=folder/m/(m+'-'+phase)
            trains=json.loads(properties(p)['PacketEvidence'])['stem_trains']
            if phase=='cold':
                require(len(trains)==1 and decode(trains[0])==r['stem'],'cold train')
            else:
                require(len(trains)==11,'missing stem recording')
                starts.extend(decode(t)+[z[0] for z in t[1::2]] for t in trains)
        lines.extend([*z['ticks'],*t] for z,t in zip(records,starts))
    require(len(lines)==34,'record count')
    return ''.join(' '.join(map(str,row))+'\n' for row in lines)


def describe(folder,m,d,reference,tmp):
    pred=forecast(folder,m,tmp/'check_packet_restricted')
    r,records=native(folder,m)
    r['prediction']=pred
    if r['error']:
        require(m=='D-R' and folder.name=='C14R' and r['training_windows']==2 and
                r['pair']['gap']<0,'unexpected gate')
        return r,[]
    require(len(records)==33 and [z['ticks'] for z in records]==[p.ticks for p in d.test],
            'wrong order')
    text=freeze_lines(folder,m,r,records)
    values=subprocess.check_output([tmp/'replay_packet_restricted'],text=True,input=text,timeout=300)
    require(len(values.splitlines())==33,'incomplete equation replay')
    for line,z in zip(values.splitlines(),records):
        tick,peak=line.split()
        require(z['spikes']==([] if int(tick)<0 else [int(tick)]),'equation mismatch')
        if not z['spikes']:require(abs(float(peak)-z['peak'])<1e-10,'peak mismatch')
    target,=[z for z in records if z['kind']=='target']
    neg=[z for z in records if z['kind']!='target']
    best=max(neg,key=lambda z:z['peak'])
    level=r['model']['threshold']
    r.update(observed=33,onsets=target['spikes'],cold=True,threshold=level,
             fp=sum(bool(z['spikes']) for z in neg),
             fp_inputs=[z['ticks'] for z in neg if z['spikes']],closest=best['ticks'],
             minimum_percent=100*(1-best['peak']/level),
             target_percent=100*(r['model']['late_max']/level-1),
             latency_ms=[(t-d.target.ticks[-1])/20. for t in target['spikes']])
    r['changed']={}
    for other in REFERENCE:
        if other[0]!=m[0] or reference[0][other]=='refused':continue
        old=[json.loads(row[other]) for row in reference]
        r['changed'][other]=dict(decisions=[z['ticks'] for z,v in zip(records,old)
                                             if bool(v)!=bool(z['spikes'])],
                                 responses=[z['ticks'] for z,v in zip(records,old) if v!=z['spikes']])
    return r,records


def table(rows,filename,headers):
    with open(filename,'x',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';')
        writer.writerow(headers)
        writer.writerows(rows)


def compare(root,tmp):
    old=root.parent/'S25'
    manifest=read(old/'manifest.json')
    for name in ('summary.json','pairs.csv'):
        require(sha(old/name)==manifest[name],'S25 source')
    previous=read(old/'summary.json')
    with open(old/'pairs.csv',encoding='utf-8-sig') as file:
        all_inputs=list(csv.DictReader(file,delimiter=';'))
    require(len(all_inputs)==99,'historical inputs')
    results={}
    pairs=[]
    stats=[]
    def fmt(x):
        return '' if x is None else format(x,'.10g').replace('.',',')
    for case,methods in CASES.items():
        folder=root/case
        c,d,h=sealed(folder)
        require(c==read(old/case/'sealed/commitment.json') and
                c['design']==previous[case]['design'],'not paired')
        reference=[row for row in all_inputs if row['case']==case]
        require(len(reference)==33 and all(int(row['slot'])==i and
                tuple(map(int,row['ticks'].split()))==p.ticks and
                row['kind']==contrast_group(d.target,p) for i,(p,row) in
                enumerate(zip(d.test,reference))),'pairing')
        arms={}
        for m in methods:
            r,records=describe(folder,m,d,reference,tmp)
            arms[m]=r
            for i,row in enumerate(reference):
                row[m]=json.dumps(records[i]['spikes']) if records else 'refused'
                row[m+' peak']=records[i]['peak'] if records else ''
        for m in ['D-S','D-R','D-RC','D-full','A-S','A-RC','A-if','A-full']:
            if m not in methods and m not in REFERENCE:continue
            r=arms[m] if m in arms else previous[case]['results'][m]
            src='S26' if m in arms else 'S25' if not r['historical'] else case
            request=r.get('request',{})
            if m.startswith('D-'):
                layout=' / '.join(str(request[k]) for k in ('site','length') if k in request)
            else:
                layout=' / '.join(map(str,request.get('unit_links',request.get('delays',[]))))
            stats.append([case,m,src,r['error'] or 'Завершено',layout,r['training_windows'],
                          ' '.join(map(str,r.get('onsets',[]))),
                          ' '.join(map(fmt,r.get('latency_ms',[]))),
                          r['fp'],32 if r['observed'] else '',
                          *[fmt(r.get(k)) for k in ('training_gap','target_percent','minimum_percent',
                                                   'train_cpu','cpu')]])
        for row in reference:
            pairs.append([row[k] for k in ('case','slot','kind','ticks')]+
                         [row.get(k,'') for k in cols()])
        results[case]=dict(target=d.target.ticks,design=c['design'],results=arms)
    evidence=evaluate_pairs(root)
    require(evidence==read(root/'probes/results.json'),'changed supplementary diagnostic')
    table(pairs,tmp/'pairs.csv',['case','slot','kind','ticks',*cols()])
    table(stats,tmp/'comparison.csv',['Задача','Вариант','Источник','Обучение','Участки или длины',
        'Учебные окна','Разряд на цели, такты','От четвертого импульса, мс','Ложные реакции','Помехи',
        'Учебная разность','Превышение порога на цели, %','До порога на сильнейшей помехе, %',
        'Процессорное время обучения, с','Процессорное время полного цикла, с'])
    return results


def cols():
    return [k for m in ('D-S','D-R','D-RC','D-full','A-S','A-RC','A-if','A-full')
            for k in (m,m+' peak')]


if __name__=='__main__':
    print(json.dumps(compare(Path(sys.argv[1]),Path(sys.argv[2]).resolve()),ensure_ascii=False,
                     sort_keys=True,allow_nan=False))
