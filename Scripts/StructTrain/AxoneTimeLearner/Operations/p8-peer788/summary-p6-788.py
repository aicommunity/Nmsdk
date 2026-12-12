"""Descriptive P6 summary of the immutable catalogue 432. No simulation or fitting."""
from collections import Counter
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer788-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as s
P=s.read(OWN/'protocol.json')
s.need(P['kind']=='axone_saved_p6_summary788' and P['node']=='AQUA3060' and
       all(P[k] is False for k in ('Native_allowed','models_allowed','threshold_change_allowed','new_claims_allowed','new_tickets_allowed')),'role')
ctx=s.PeerControl(788,Path(__file__),P,source_files=4)
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OUT=D/'Reviews/p6-summary788-01'
SPANS=(25,50,100,200,480)
RULES=('managed','teacher_plastic','teacher_frozen','activity_plastic','activity_frozen')


def universe():
    expected={}
    for span in SPANS:
        for cap in (25,1000):
            for mode in ('ns','rs'):
                for tag in ['canonical_b128','canonical_b512','canonical_b2048']+[f'hetero_s0{k}_b2048' for k in range(10)]:
                    name=f'axone_span{span}_c{cap}pf_{mode}_{tag}'
                    expected[name]=('P4',span,cap,mode,tag.split('_')[0],int(tag.split('_b')[1]),'managed')
        for init in ('uniform','hetero'):
            for rule in RULES:
                expected[f'span{span}_{init}_{rule}']=('P5',span,25,None,init,None,rule)
    return expected


def normalize(data):
    expected=universe()
    main=sorted(k for k in expected if k.startswith('axone_'))
    s.need(data['kind']=='axone_accounted_frozen_parent_catalog' and data['analysis_complete'] and
           not data['p6_full_numeric_completion'] and len(expected)==310 and
           [v['model_id'] for v in data['parents']]==sorted(expected),'exact_universe')
    result=[]
    for v in data['parents']:
        name=v['model_id']
        family,span,cap,mode,init,budget,rule=expected[name]
        evidence=('direct_local' if family=='P5' else 'retained_composite' if name in main[:10]
                  else 'retained_postcal_partial' if name in main[60:70] else 'direct_main')
        full=evidence!='retained_postcal_partial';direct=evidence.startswith('direct')
        accepted=v['classifier_accepted_before_test'];cal=v['calibration']
        s.need((v['source_family'],v['span_ms'],v['M'],v['frequency_hz'],v['evidence_kind'])==
               (family,span,4,20000,evidence) and v['complete_numeric_observations'] is full and
               v['original_native_execution_verified'] is direct and v['original_runtime_uncertainty_preserved'] is (not direct)
               and v['diagnostic_evaluation'] is (not accepted) and v['actual_samples']==30001*v['actual_windows'],'status_'+name)
        line=dict(model=name,family=family,span_ms=span,cap_pf=cap,mode=mode,initial=init,budget=budget,rule=rule,
                  evidence=evidence,full=full,original_native_verified=direct,windows=v['actual_windows'],
                  accepted=accepted,calibration=cal['state'],confirmed=cal['confirmed'],threshold=cal['threshold'])
        for key,prefix,neg in [('independent_counts','test',256),('historical_counts','history',7)]:
            x=v[key]
            if full:
                s.need(all(type(x[k]) is int and x[k]>=0 for k in ('TP','FP','FN','TN')) and
                       x['TP']+x['FN']==1 and x['TN']+x['FP']==neg,'panel_'+name)
            else:s.need(x is None and accepted is False,'partial')
            for k in ('TP','FP','FN','TN','target_trials_with_outside_spikes'):
                line[prefix+'_'+k]=x.get(k) if full else None
        result.append(line)
    s.need(Counter(v['evidence'] for v in result)==dict(direct_main=240,direct_local=50,retained_composite=10,retained_postcal_partial=10),'partition')
    for v in result:
        if v['family']=='P5':
            managed=v['rule']=='managed'
            s.need(v['accepted']==managed and v['test_TP']==int(managed) and
                   v['test_FP']==int(managed and v['span_ms']==50) and v['history_FP']==0 and
                   v['history_TP']==int(managed),'local_crosscheck')
    return result


def summarize(group):
    complete=[r for r in group if r['full']]
    accepted=[r for r in complete if r['accepted']]
    diag=[r for r in complete if not r['accepted']]
    def metrics(subset):
        return dict(n=len(subset),hit=sum(r['test_TP'] for r in subset),
                    any_FP=sum(r['test_FP']>0 for r in subset),
                    max_FP=max((r['test_FP'] for r in subset),default=None),
                    no_test_error=sum(r['test_TP']==1 and r['test_FP']==0 for r in subset),
                    no_history_error=sum(r['history_TP']==1 and r['history_FP']==0 for r in subset),
                    history_clean_test_error=sum(r['history_TP']==1 and r['history_FP']==0 and
                        (r['test_FN'] or r['test_FP']>0) for r in subset))
    return dict(total=len(group),partial=len(group)-len(complete),accepted=metrics(accepted),diagnostic=metrics(diag))


def table(name,rows):
    with (OUT/'Tables'/name).open('x',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)


def worker():
    result=dict(complete=False,models_executed=False,training_repeated=False,p7_executed=False,
                threshold_changed=False,primary_traces_reread=False)
    try:
        own,_=ctx.declaration()
        sealed=D/'Seals/accounted-parents310-432-01'
        ptr=sealed/'pointer.archive.json';man=sealed/'manifest.json'
        file=D/'Experiments/accounted-parents310-432-01/result.json'
        def provenance():
            s.need(s.record(ptr)==P['pointer'],'pointer')
            p=s.read(ptr);s.need(s.record(man)==p['manifest']==P['manifest'],'manifest')
            m=s.read(man);s.need(m['archive_id']==p['archive_id'] and m['attempt_relative']==p['attempt_relative']==file.parent.relative_to(D).as_posix()
                and m['files']=={'result.json':P['catalogue']} and s.record(file)==P['catalogue'],'catalogue')
        provenance()
        data=s.read(file,2*s.MIB)
        rows=normalize(data)
        OUT.mkdir()
        (OUT/'Tables').mkdir();(OUT/'Figures').mkdir()
        table('conditions.csv',rows)
        stats={};flat=[]
        for family in ('P4','P5'):
            for span in SPANS:
                base=[r for r in rows if r['family']==family and r['span_ms']==span]
                s.need(len(base)==(52 if family=='P4' else 10),'by_duration')
                for factor in (('all','cap_pf','mode','initial','budget','evidence') if family=='P4' else ('all','rule','initial')):
                    for level in sorted(set(r.get(factor,'all') for r in base)):
                        sub=[r for r in base if r.get(factor,'all')==level]
                        group=summarize(sub)
                        if factor=='all':stats[f'{family}_{span}']=group
                        flat.append(dict(family=family,span_ms=span,factor=factor,level=level,total=group['total'],partial=group['partial'],
                              **{part+'_'+k:v for part in ('accepted','diagnostic') for k,v in group[part].items()}))
        table('strata.csv',flat)
        summary=dict(groups=stats,overall={k:summarize([r for r in rows if r['family']==k]) for k in ('P4','P5')},
                 provenance=P,producer_root=own['root_commit'],producer_bin=own['bin_commit'],rows=rows)
        s.save(OUT/'Results.json',summary)
        run=subprocess.run([r'C:\Projects\nmsdk-axone-analysis\py313-mpl3107\Scripts\python.exe','-B',str(ctx.entry),'--plot'],
             capture_output=True,timeout=140,creationflags=0x08000000)
        s.need(run.returncode==0,run.stderr[:1024].decode(errors='replace'))
        report(summary)
        provenance()
        files={f.relative_to(OUT).as_posix():s.record(f) for f in OUT.rglob('*') if f.is_file()}
        s.need(len(files)==7 and sum(r['bytes'] for r in files.values())<8*s.MIB,'output_bounds')
        s.save(OUT/'manifest.json',dict(kind=P['kind'],destination=P['destination'],files=files,
                 models_executed=False,threshold_changed=False))
        result.update(complete=True,overall=summary['overall'],catalogue_unchanged=True,manifest=s.ref(OUT/'manifest.json'))
    except Exception:result['error']=traceback.format_exc()
    s.save(ctx.out/'verification.json',dict(result,finished=True))
    return 0 if result['complete'] else 1


def report(summary):
    main=summary['overall']['P4'];a=main['accepted'];d=main['diagnostic']
    text=f"""# Независимая оценка P6 на пяти длительностях

Для основной серии из 260 состояний после обучения P4 до Test принято {a['n']} классификаторов с полными численными наблюдениями. Из них {a['no_test_error']} распознали цель и отклонили все 256 отвлекающих паттернов. Ещё {d['n']} полных состояний проверены в диагностическом режиме. Для {main['partial']} состояний полная матрица ошибок отсутствует.

## Метод подсчёта

Единица учёта — сохранённое состояние модели. Один генератор передаёт пачку из четырёх импульсов при 20 кГц. На каждое полное состояние приходится одно предъявление цели и 256 отрицательных примеров в основной панели, отдельно одна цель и семь отрицательных примеров в исторической. Повторное предъявление общей панели разным моделям не создаёт независимых выборок входов.

По сохранённому каталогу независимых чтений сопоставлены две серии. P4 включает по 12 канонических и 40 неоднородных условий на длительность. P5 включает по два начальных состояния для управляемого поиска и четырёх вариантов локального правила с контролями. Порог из калибровки сохранён. Полнота численных наблюдений и принятие классификатора до Test проверялись раздельно.

## Результаты для принятых классификаторов

В таблице приведены количества состояний. Столбец «Есть FP» учитывает каждое состояние с хотя бы одним ложным ответом один раз. Под отсутствием ошибок понимаются TP = 1 и FP = 0 в соответствующей панели. Ответы вне окна учитываются отдельным полем в таблице условий. Эти показатели не заменяют более строгие требования к форме и времени отклика.

| Серия | мс | Всего | Неполные | Диагностические полные | Принятые полные | Цель распознана | Есть FP | Без ошибок из 257 | Без ошибок из 8 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
"""
    for series in ('P4','P5'):
        for span in SPANS:
            g=summary['groups'][f'{series}_{span}'];x=g['accepted']
            text+=f"| {series} | {span} | {g['total']} | {g['partial']} | {g['diagnostic']['n']} | {x['n']} | {x['hit']} | {x['any_FP']} | {x['no_test_error']} | {x['no_history_error']} |\n"
    text+=f"""
На рисунке показано, как распределяются 52 состояния основной серии для каждой длительности. Частичные наблюдения выделены отдельно.

![Состояния основной серии по итогам калибровки и Test](Figures/states.png)

Среди принятых состояний P4 в {a['history_clean_test_error']} случаях исторические восемь примеров пройдены без ошибок, но в расширенной панели встретилась ошибка. Максимальное число ложных ответов у одного принятого состояния P4 составило {a['max_FP']} из 256. Результат исторической панели нельзя использовать как гарантию правильной классификации новых входов.

## Контроли и неполные наблюдения

Среди {d['n']} полных диагностических состояний P4 цель распознали {d['hit']}, ложные ответы встретились у {d['any_FP']}. В серии P5 все 40 локальных состояний пропустили цель без ложных ответов. Десять управляемых состояний P5 распознали цель. При 50 мс у обоих начальных состояний был один ложный ответ на той же панели. Детали приведены в [таблице условий](Tables/conditions.csv).

Для 240 состояний P4 и 50 состояний P5 подтверждено исходное исполнение. Для десяти состояний P4 численные наблюдения собраны из нескольких сохранённых частей. Неопределённость исходного исполнения отмечена в поле original_native_verified. Ещё десять состояний P4 имеют частичные записи после калибровки. Пустые ячейки результатов Test для них означают отсутствие полных измерений. Нулевые значения им не присваивались.

## Границы интерпретации и происхождение

Это повторная сводка каталога 432 без моделирования и повторного чтения первичных трасс. Сравнение длительностей описывает результаты проверенных условий. Состав принятых состояний может различаться. В [разбиениях](Tables/strata.csv) каждый фактор рассматривается отдельно. Строки разных разбиений пересекаются и не суммируются. Значения порогов приведены в условных единицах. Результаты P8 учитываются отдельно.

[Машинная запись](Results.json) содержит идентификаторы моделей, параметры группировки, обе матрицы ошибок, контрольные суммы исходных файлов и версии кода. Исходный каталог на .15 хранится в Experiments/accounted-parents310-432-01/result.json относительно корня данных. Его неизменность проверена по запечатанному манифесту.
"""
    (OUT/'Report.ru.md').write_text(text,encoding='utf-8')


def plot():
    os.environ['MPLCONFIGDIR']=str(ctx.out/'mpl788')
    import matplotlib
    s.need(matplotlib.__version__=='3.10.7','renderer')
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    groups=s.read(OUT/'Results.json')['groups']
    fig,ax=plt.subplots(figsize=(9,4.6))
    left=[0]*5
    for label,color,metric in [
        ('Приняты, без ошибок','#126c68',lambda g:g['accepted']['no_test_error']),
        ('Приняты, есть ошибки','#b54e24',lambda g:g['accepted']['n']-g['accepted']['no_test_error']),
        ('Диагностические','#526c8d',lambda g:g['diagnostic']['n']),
        ('Неполные','#dbdfe4',lambda g:g['partial'])]:
        values=[metric(groups[f'P4_{span}']) for span in SPANS]
        ax.barh(range(5),values,left=left,color=color,label=label,height=.65)
        for i,v in enumerate(values):
            if v:ax.text(left[i]+v/2,i,str(v),ha='center',va='center',color='black' if color=='#dbdfe4' else 'white',weight='bold',fontsize=9)
            left[i]+=v
    s.need(left==[52]*5,'stack_totals')
    ax.set(yticks=range(5),yticklabels=[str(n) for n in SPANS],ylabel='Длительность, мс',
           xlabel='Число состояний',xlim=(0,52),xticks=[0,10,20,30,40,52])
    ax.invert_yaxis()
    ax.spines[['right','top','left']].set_visible(False)
    ax.legend(loc='lower center',bbox_to_anchor=(.5,1.01),ncol=2,frameon=False)
    fig.tight_layout()
    for ext in ('svg','pdf','png'):fig.savefig(OUT/'Figures'/('states.'+ext),dpi=160)
    plt.close(fig)


if __name__=='__main__':
    if sys.argv[1:]==['--plot']:plot()
    else:raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())

