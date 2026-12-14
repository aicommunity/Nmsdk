"""Publish full retained743 pulse observations; no new model calculations."""
import csv
import math
import os
from pathlib import Path
import subprocess
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer744-source-01';OUT=D/'Reviews/p8-passive-conduction744-scientific-01'
DESTINATION=r'E:\OneDrive\Science\AI\AIMI\Doktorat-AxoneTimeLearner\2026-12-12-P8-passive-conduction-D1'
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_passive_conduction744_report' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','new_claims_allowed','new_reservations_allowed')),'existing743_only')
ctx=support.PeerControl(744,Path(__file__),P,source_files=5)
def render(directory):
    os.environ['MPLCONFIGDIR']=str(directory/'renderer-cache')
    import matplotlib
    support.need(matplotlib.__version__=='3.10.7','qualified_renderer')
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9})
    data=support.read(directory/'events.json');sites=data['sites']
    end=max(e['end_tick'] for row in sites for key in ('input_events','output_events') for e in row[key])
    end=max(end,max(e['end_tick'] for e in data['source_events']))
    xmax=max(80,math.ceil(end/200)*10+5)
    fig,axes=plt.subplots(1,2,figsize=(14,11),sharey=True)
    for ax,key,title in zip(axes,('input_events','output_events'),('Входы участков','Выходы участков')):
        allrows=[data['source_events']]+[row[key] for row in sites]
        for n,events in enumerate(allrows):
            changed=n>0 and sites[n-1]['pulse_count_changed']
            color='#b2182b' if changed else '#2166ac'
            ax.broken_barh([(e['onset_tick']/20,(e['end_tick']-e['onset_tick'])/20) for e in events],(n-.24,.48),facecolors=color)
            ax.text(xmax*.99,n,str(len(events)),ha='right',va='center',fontsize=8)
        ax.set_xlim(0,xmax);ax.set_ylim(len(sites)+.6,-.7)
        ax.set_yticks(range(len(sites)+1),['Источник']+[row['path'] for row in sites])
        ax.set_title(title);ax.set_xlabel('Время от начала окна, мс');ax.grid(axis='x',alpha=.2)
    fig.suptitle('Первое эталонное окно 50 мс: пассивные промежуточные измерения\nКрасным отмечены участки с разным числом входных и выходных импульсов',fontsize=12)
    fig.tight_layout(rect=(0,0,1,.95))
    for ext in ('png','svg','pdf'):fig.savefig(directory/'Figures'/('intermediate-events.'+ext),dpi=220)
    plt.close(fig)
    support.save(directory/'renderer.json',dict(python=sys.version,matplotlib=matplotlib.__version__,backend=matplotlib.get_backend()))
def worker():
    value=dict(complete=False,models_executed=False,new_experiments=False,causal_mechanism_established=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        for name in ('Figures','Tables','Sources'):(OUT/name).mkdir()
        base='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-conduction740743-closed/'
        references=[]
        for stage in (740,743):
            for name in ('owner.json','verification.json'):
                path=C/('p8-peer'+str(stage)+'-aqua3060-01')/name
                support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],base+str(stage)+'/'+name),'exact_closed_source')
                (OUT/'Sources'/(str(stage)+'-'+name)).write_bytes(path.read_bytes());references.append(support.ref(path))
        checked=support.read(C/'p8-peer743-aqua3060-01/verification.json')
        support.need(checked['complete'] is checked['baseline_numerical_equivalence_for_recorded_window'] is True and
            checked['whole_D1_execution_accepted'] is checked['cleanup_accepted'] is False and
            support.natural(support.read(C/'p8-peer743-aqua3060-01/owner.json')),'accepted_retained_reading_not_successful_cleanup')
        for field,target in (('comparison','Sources/comparison.json'),('intermediate_reading','events.json')):
            row=checked[field];support.need(support.record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'exact_reading')
            (OUT/target).write_bytes(Path(row['path']).read_bytes());references.append(support.ref(row['path']))
        data=support.read(OUT/'events.json')
        support.need(data['complete'] is data['interpretable_against_baseline'] is True and len(data['sites'])==21 and
            data['count_changing_sites']==['Leaf'+str(n)+'.Segment1' for n in range(1,5)],'actual21site_reading')
        with (OUT/'Tables/events.csv').open('x',encoding='utf-8-sig',newline='') as stream:
            writer=csv.writer(stream);writer.writerow(['site','channel','ordinal','onset_tick','end_tick','onset_ms','end_ms','peak_model_units','right_censored'])
            rows=[('source','output',data['source_events'])]
            for site in data['sites']:
                for channel in ('input','output'):rows.append((site['path'],channel,site[channel+'_events']))
            for site,channel,events in rows:
                for n,event in enumerate(events):writer.writerow([site,channel,n,event['onset_tick'],event['end_tick'],event['onset_tick']/20,event['end_tick']/20,event['peak'],event['right_censored']])
        with (OUT/'Tables/site-counts.csv').open('x',encoding='utf-8-sig',newline='') as stream:
            writer=csv.writer(stream);writer.writerow(['site','input_pulses','output_pulses','count_changed','right_censored'])
            for row in data['sites']:writer.writerow([row['path'],row['input_pulse_count'],row['output_pulse_count'],row['pulse_count_changed'],row['any_right_censored']])
        python=Path(r'C:\Projects\nmsdk-axone-analysis\py313-mpl3107\Scripts\python.exe')
        done=subprocess.run([str(python),'-I','-B',str(Path(__file__)),'--render',str(OUT)],capture_output=True,timeout=180,creationflags=0x08000000)
        support.need(done.returncode==0,'bounded_renderer:'+done.stderr.decode(errors='replace')[:1000])
        table='\n'.join('| '+row['path']+' | '+str(row['input_pulse_count'])+' | '+str(row['output_pulse_count'])+' |' for row in data['sites'])
        report='''# Пассивное наблюдение проведения пачки в аксонном дереве

## Модель и метод

Исследован один исходный паттерн длительностью 50 мс с четырьмя импульсами,
одним получателем и неоднородными начальными задержками. Источник — обычный
генератор импульсов; каждая ветвь получает полную пачку. Сохранены исходный
учительский сигнал, параметры модели и входные файлы предыдущего опыта.
Наблюдались вход и выход каждого из 21 существующего участка, для сегментов
также суммарный потенциал мембраны. Новые сигнальные связи не добавлялись.
Потенциалы и амплитуды выражены в условных единицах модели.

Выполнено первое эталонное окно из 30001 отсчёта при 20 кГц (1,5 с).
Независимый читатель проверил все 450015 общих и 210007 значений обратной
связи по binary64 без допуска; они совпали с исходной записью. Совпали
начальные fingerprints и измеренные события. Подмена одного значения на
1 ULP в памяти читателя была обнаружена; первичные файлы не изменялись [1].

## Промежуточные сигналы

На рисунке показаны все зарегистрированные импульсы источника, входов
и выходов участков. Числа справа — количество событий. Участки с различным
количеством входных и выходных импульсов выделены красным. Масштаб времени
охватывает все зарегистрированные события; полные трассы окна сохранены.

![Импульсы промежуточных участков](Figures/intermediate-events.png)

| Участок | На входе | На выходе |
|---|---:|---:|
'''+table+'''

Различие количества событий обнаружено на первых сегментах четырёх частных
ветвей: Leaf1.Segment1 — Leaf4.Segment1. Это локализует наблюдаемое изменение
пакета по измерительным точкам. Механизм изменения пока не установлен:
для причинного вывода требуются отдельные контрасты с учительским сигналом,
получателем и изолированным сегментом. События не удалялись и не сопоставлялись
с выборочным отбрасыванием дополнительных импульсов.

## Ограничения исполнения

После записи трасс завершение диагностической сессии отклонено с сообщением
`invalid_axone_arbor_source: explicit quiescent Reset required`.
Процессы закрылись без принудительного завершения потомков. Совпадение
записанного окна подтверждено отдельно; корректное завершение всего D1
не принято. Обучающих обновлений, калибровки и тестовой классификации не было.
Этот опыт не доказывает эффективность обучения или общую частоту ошибок.

## Источники

[1] Закрытая попытка740 и независимое чтение743 на 10.245.1.15.
Первичные данные: E:/Nmsdk-AxoneTimeLearner-Data/Reviews/p8-conduction740-first-reference-01.
Чтение: Reviews/p8-conduction743-retained-reading-01. Точные протоколы,
результат сравнения и контрольные суммы источников сохранены в Sources
и source-manifest.json этого выпуска. Таблицы всех событий и количеств
импульсов приведены в Tables.
'''
        (OUT/'Report.md').write_text(report,encoding='utf-8')
        support.save(OUT/'source-manifest.json',dict(producer_root=own['root_commit'],producer_bin=own['bin_commit'],sources=references))
        from p8_peer_closed_transport import inventory
        files,total=inventory(OUT,32*1024**2,200)
        support.save(OUT/'manifest.json',dict(kind='axone_scientific_descriptive_report',schema_version=1,destination=DESTINATION,
            files=files,models_executed=False,whole_D1_execution_accepted=False,causal_mechanism_established=False))
        support.need(all(support.record(row['path'])=={k:row[k] for k in ('bytes','sha256')} for row in references),'all_original_sources_unchanged')
        value.update(complete=True,producer_root=own['root_commit'],report_manifest=support.ref(OUT/'manifest.json'),output_bytes=total)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value);return 0 if value['complete'] else 1
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--render':render(Path(sys.argv[2]))
    else:raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())