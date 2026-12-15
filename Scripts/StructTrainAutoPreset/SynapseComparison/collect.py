"""Verify native states and measure controlled responses without re-optimizing."""
import math,statistics,zipfile,hashlib
from matrix import *
from metrics import rows,rms

def table(name,values):
    with (out/name).open('w',encoding='utf-8-sig',newline='') as h:
        f=csv.DictWriter(h,fieldnames=list(values[0]))
        f.writeheader()
        f.writerows(values)

def value(l,k,m,r):
    p=folder(l,k,m,r)
    g=check(l,k,m,r)
    j=json.loads((p/'result.json').read_text())
    assert all(sha(base/l/k/m/f)==v for f,v in j['inputs'].items())
    events=[line.split(',') for line in j['events']]
    assert events[0][2:4]==[str(int(m!='B')),'0'] and events[0][-1]=='2000'
    assert events[0][-2]==('0.0115' if m=='B' else '100')
    it=trace(p)
    t=round(float(events[1][1])-float(events[0][1]),9)
    done=events[1][0]=='stop'
    assert (2 in g)==done
    if r==1:
        native=json.loads((folder(l,k,m,'1-stock')/'result.json').read_text())
        assert identical(native['graph'],g[1]) and (native['need']=='0')==done
    if m=='C':assert graphs(folder(l,k,'B',r))[0]==g[0]
    if m=='B':assert t==0 and not it
    if r!=1:
        for name in ['graph.csv','iterations.csv','wave.csv','channels.csv']:
            if (p/name).exists():assert (p/name).read_bytes()==(folder(l,k,m,1)/name).read_bytes(),(p,name)
    a=dict(scheme=l,key=k,mode=m,rep=r,source='new',state='complete' if done else 'limit',
        train_s=t,wall=j['wall'],iterations=len(it),initial=shape(g[0]),final=shape(g[1]))
    if not done:
        assert t==100
        return a
    assert [float(x[-1]) for x in events if x[0]=='window']==[100,0.0115]
    assert math.isclose(float(events[-1][1])-float(events[-2][2]),.6665)
    w=peaks(p)
    amp=w[1]['a'];times=w[1]['t']
    assert all(h>0 and t>=i for h,t,i in zip(amp,times,w[1]['inputs'])),p
    dt=[1000*(x-times[-1]) for x in times[:4]]
    rel=[x/unit-1 for x in amp[:4]]
    a.update(total_s=t+.6665,neutral=w[1],working=w[2],max_ms=max(map(abs,dt)),rms_ms=rms(dt),
             relmax=max(map(abs,rel)),relrms=rms(rel))
    return a

def read_all():
    past=json.loads((old/'results.json').read_text())
    data=[]
    for l in labels:
        for k in keys:
            for m in 'ABC':
                if l=='Mixed' and m=='A':
                    for r in past:
                        if r['key']==k and r['mode']=='A':
                            assert r['repeat_equal'] and all(sha(base/l/k/m/f)==v for f,v in r['inputs'].items())
                            a={c:r[c] for c in ('key','mode','rep','state','initial','final','iterations','train_s','total_s','neutral','working','max_ms','rms_ms','wall')}
                            data.append(dict(scheme=l,source='III',relmax=r['unit']['relmax'],relrms=r['unit']['relrms'],**a))
                else:
                    for i in [1,2,3]:data.append(value(l,k,m,i))
    assert len(data)==234
    return data

def summarize(data):
    main={(a['scheme'],a['key'],a['mode']):a for a in data if a['rep']==1}
    paired=[]
    for (l,k,m),a in main.items():
        b=main[l,k,'A']
        ok=a['state']=='complete'
        compare=ok and m=='C' and b['state']=='complete'
        spikes=a['working']['spikes'] if ok else []
        paired.append(dict(scheme=l,key=k,mode=m,status=a['state'],D0=a['initial']['D'],S0=a['initial']['S'],
          D=a['final']['D'],S=a['final']['S'],iterations=a['iterations'],train_s=a['train_s'],
          total_s=a.get('total_s'),max_ms=a.get('max_ms'),rms_ms=a.get('rms_ms'),amp_max=a.get('relmax'),
          amp_rms=a.get('relrms'),spikes=len(spikes) if ok else None,first_spike_s=spikes[0] if spikes else None,
          K=b['train_s']/a['train_s'] if compare else None,savings=1-a['train_s']/b['train_s'] if compare else None,
          same_structure=a['final']==b['final'] if compare else None))
    table('pairs.csv',paired)
    summary=[]
    for l in labels:
        for m in 'ABC':
            group=[a for a in paired if a['scheme']==l and a['mode']==m and a['status']=='complete']
            fields=['iterations','train_s','total_s','max_ms','rms_ms','amp_max','amp_rms']

            summary.append(dict(scheme=l,mode=m,n=len(group),single=sum(a['spikes']==1 for a in group),
                multi=sum(a['spikes']>1 for a in group),none=sum(a['spikes']==0 for a in group),
                sum_train=sum(a['train_s'] for a in group),**{x:statistics.median(v[x] for v in group) for x in fields},
                K=statistics.median(a['K'] for a in group) if m=='C' else None,
                savings=statistics.median(a['savings'] for a in group) if m=='C' else None))
    table('summary.csv',summary)
    return paired

def describe(data):
    for a in data:
        l,k,m=a['scheme'],a['key'],a['mode']
        layout='все синапсы по 86 МОм' if l=='Equal' else 'первый синапс 86 МОм, каждый следующий 1 ГОм'
        method={'A':'Обучение с нуля','B':'Только расчёт структуры','C':'Расчёт структуры и дообучение'}[m]
        label='среднее № 51 и № 61' if k=='mean' else '№ '+k
        setup='На входе каждого дендрита изначально один синапс.' if m=='A' else (
            'Длины и числа синапсов рассчитаны до запуска по формулам Головнина. Использованы целые рекомендации до проверки допуска по амплитуде. R и C мембран базовые. '
            'Ориентир амплитуды измерен на отдельном единичном нейроне. Сохранённая начальная структура загружается с выключенным встроенным пересчётом.')
        result='Ожидается достижение лимита.' if a['status']=='limit' else (
            f"Модельное время обучения {a['train_s']:.3f} с, с контрольным предъявлением {a['total_s']:.4f} с. "
            f"Максимальная ошибка времени {a['max_ms']:.1f} мс, амплитуды {100*a['amp_max']:.2f}%. Число выходных импульсов за контрольное окно — {a['spikes']}.")
        text=f"""# Iris {label}. {m}. {method}

Условия синаптической передачи — {layout}. Вес каждого синапса равен 1. Одно и то же правило применяется к начальной структуре и к синапсам, возникающим в ходе обучения. {setup}

## Проверка

Откройте свежую копию проекта. На старте должны быть D = {a['D0']} и S = {a['S0']}. Проверьте числа сегментов и возбуждающих синапсов по входам Subject.Neuron. Запустите расчёт при частоте 1,5 Гц и шаге 0,5 мс. {'Убедитесь, что обучение не включается и структура остаётся неизменной.' if m=='B' else 'Порог обучения 100. Дождитесь выключения IsNeedToTrain, предел 100 модельных секунд.'} Измерьте выходной импульс при рабочем пороге 0,0115. Для оценки потенциалов стенд предъявляет готовой структуре тот же образец с порогом 100 без дальнейших коррекций.

## Ожидаемые результаты

Итераций — {a['iterations']}. Итоговые длины D = {a['D']} и числа синапсов S = {a['S']}. {result} Время пиков отсчитывается относительно пятой сомы, амплитуда сопоставляется с физическим эталоном {unit:.10f}. Сравните с двумя соседними режимами для того же паттерна и с другой схемой сопротивлений.
"""
        (base/l/k/m/'README.md').write_text(text,encoding='utf8')
def pack():
    hashes={};duplicates={};known={}
    with zipfile.ZipFile(out/'observations.zip','w',zipfile.ZIP_DEFLATED) as z:
        for l in labels:
            for p in sorted((work/('Syn'+l)).glob('*/result.json')):
                for f in sorted(p.parent.iterdir()):
                    if f.suffix not in ('.csv','.json'):continue
                    name=f.relative_to(work).as_posix()
                    h=hashes[name]=sha(f)
                    if h in known:duplicates[name]=known[h]
                    else:
                        z.write(f,name)
                        known[h]=name
        z.writestr('index.json',json.dumps(dict(sha256=hashes,duplicates=duplicates)))
if __name__=='__main__':
    data=read_all()
    (out/'results.json').write_text(json.dumps(data,indent=2,allow_nan=False),encoding='utf8')
    describe(summarize(data))
    pack()
