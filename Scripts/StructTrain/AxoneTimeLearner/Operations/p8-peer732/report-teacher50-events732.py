"""Publish a descriptive event figure from closed731; never rerun a model."""
import csv
import os
from pathlib import Path
import subprocess
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer732-source-01'
OUT=D/'Reviews/p8-teacher50-events732-scientific-01'
ACCEPTED=D/'Reviews/p8-teacher50-observation731-01'
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/'
DESTINATION=r'E:\OneDrive\Science\AI\AIMI\Doktorat-AxoneTimeLearner\2026-12-12-P8-span50-teacher-observation'
PLOT_PYTHON=Path(r'C:\Projects\nmsdk-axone-analysis\py313-mpl3107\Scripts\python.exe')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_teacher50_closed_event_report' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','new_claims_allowed','new_reservations_allowed',
        'threshold_change_allowed')),'existing_events_only')
ctx=support.PeerControl(732,Path(__file__),P,source_files=5)


def render(directory):
    os.environ['MPLCONFIGDIR']=str(directory/'renderer-cache')
    import matplotlib
    support.need(matplotlib.__version__=='3.10.7','qualified_existing_renderer_version')
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10})
    data=support.read(directory/'events.json');source=data['source_events'];paths=data['terminal_events']
    fig,axes=plt.subplots(1,2,figsize=(13,5),sharey=True)
    titles=['Наблюдаемые события','После вычитания заданных задержек путей']
    for panel,ax in enumerate(axes):
        for row,events in enumerate([source,*paths]):
            shift=0 if panel==0 or row==0 else data['initial_delay_ticks'][row-1]
            intervals=[((e['onset_tick']-shift)/20,(e['end_tick']-e['onset_tick'])/20) for e in events]
            ax.broken_barh(intervals,(row-.22,.44),facecolors='#2166ac' if row==0 else '#333333')
            ax.text(78.8,row,str(len(events)),ha='right',va='center',fontsize=10)
        ax.set_xlim(0,80);ax.set_ylim(4.6,-.6)
        ax.set_yticks(range(5),['Источник','Выход 1','Выход 2','Выход 3','Выход 4'])
        ax.set_title(titles[panel],fontsize=11);ax.grid(axis='x',alpha=.2)
        ax.set_xlabel('Время от начала окна, мс' if panel==0 else 'Время минус задержка пути, мс')
    fig.suptitle('Пачка 50 мс: наблюдение до изменения задержек',fontsize=13)
    fig.tight_layout(rect=(0,0,1,.95))
    for extension in ('png','svg','pdf'):fig.savefig(directory/'Figures'/('source-and-terminal-events.'+extension),dpi=220)
    plt.close(fig)
    support.save(directory/'renderer.json',dict(python=sys.version,executable=sys.executable,
        matplotlib=matplotlib.__version__,backend=matplotlib.get_backend(),models_executed=False))


def worker():
    value=dict(complete=False,Native_executed=False,models_executed=False,new_reservations_created=False,
        new_claims_created=False,threshold_changed=False,scientific_experiment_repeated=False,
        causal_mechanism_established=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        for name in ('Figures','Tables','Sources'):(OUT/name).mkdir()
        source_rows=[]
        for name in ('verification.json','owner.json'):
            path=C/'p8-peer731-aqua3060-01'/name
            support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
                RAW+'p8-observation731-closed/'+name),'exact_actual_closed731')
            (OUT/'Sources'/('diagnosis731-'+name)).write_bytes(path.read_bytes())
            source_rows.append(support.ref(path))
        accepted=support.read(C/'p8-peer731-aqua3060-01/verification.json')
        support.need(accepted['complete'] is accepted['same_actual_source_events'] is accepted['same_actual_terminal_events'] is
            accepted['archives_unchanged'] is True and accepted['Native_executed'] is accepted['models_executed'] is False and
            support.natural(support.read(C/'p8-peer731-aqua3060-01/owner.json')),'closed_actual_reading_not_new_model_execution')
        cases=[];readings=[]
        for method in ('plastic','frozen'):
            path=ACCEPTED/method/'diagnosis.json';reference=next(r for r in accepted['diagnoses'] if Path(r['path'])==path)
            support.need(support.record(path)=={k:reference[k] for k in ('bytes','sha256')} and
                path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
                    RAW+'p8-observation731-closed/'+method+'/diagnosis.json'),'exact_saved_event_diagnosis')
            case=support.read(path);cases.append(case)
            support.need(case['window_purpose']=='CapturingReferences' and case['capture_complete'] is True and
                case['packet_preserved'] is False and case['learning_presentations']==case['delay_edits']==0 and
                len(case['source_events'])==4 and case['actual_terminal_packet_counts']==[5]*4,
                'first_prelearning_full_burst_rejection')
            for events in [case['source_events'],*case['all_four_actual_terminal_events']]:
                support.need(all(0<=e['onset_tick']<e['end_tick']<=1600 and e['right_censored'] is False for e in events),
                    'all_events_fit_displayed80ms_complete_prefix')
            (OUT/'Sources'/(method+'-diagnosis.json')).write_bytes(path.read_bytes());source_rows.append(support.ref(path))
            attempt=case['attempt_id'];path=D/'Reviews/p8-full-cohort630-reading-01'/attempt/'case-reader-result.json'
            support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
                RAW+'p8-teacher50-closed630/'+method+'/reading/case-reader-result.json'),'exact_existing_TrainCal_summary')
            reading=support.read(path);support.need(reading['complete'] is True,'complete_per_case_reading')
            readings.append(reading);(OUT/'Sources'/(method+'-case-reading.json')).write_bytes(path.read_bytes())
            source_rows.append(support.ref(path))
        first=cases[0]
        support.need(cases[0]['declared_initial_delay_ticks']==cases[1]['declared_initial_delay_ticks'],'same_initial_delay_roster')
        shifted=[[(e['onset_tick']-delay,e['end_tick']-delay) for e in events] for events,delay in
            zip(first['all_four_actual_terminal_events'],first['declared_initial_delay_ticks'])]
        support.need(all(events==shifted[0] for events in shifted),'actual_terminal_timings_equal_after_declared_delay_subtraction')
        support.save(OUT/'events.json',dict(frequency_hz=20000,complete_window_samples=30001,display_ms=[0,80],
            all_source_and_terminal_events_shown=True,both_recorded_cases_have_identical_events=True,
            source_events=first['source_events'],terminal_events=first['all_four_actual_terminal_events'],
            initial_delay_ticks=first['declared_initial_delay_ticks'],data_modified=False,models_executed=False))
        with (OUT/'Tables/event-times.csv').open('x',encoding='utf-8-sig',newline='') as stream:
            writer=csv.writer(stream);writer.writerow(['method','stream','event_ordinal','onset_tick','end_tick','onset_ms','end_ms'])
            for case in cases:
                for label,events in [('source',case['source_events']),*[(f'terminal{i+1}',events) for i,events in enumerate(case['all_four_actual_terminal_events'])]]:
                    for ordinal,event in enumerate(events):writer.writerow([case['method'],label,ordinal,event['onset_tick'],
                        event['end_tick'],event['onset_tick']/20,event['end_tick']/20])
        table=[]
        with (OUT/'Tables/TrainCal-summary.csv').open('x',encoding='utf-8-sig',newline='') as stream:
            writer=csv.writer(stream);writer.writerow(['method','Train_windows','valid_observations','learning_presentations',
                'delay_edits','Train_state','Cal_windows','Cal_state','threshold_model_units'])
            for method,reading in zip(('plastic','frozen'),readings):
                train=reading['reading']['training'];outcome=train['receiver_outcomes'][0]
                cal=reading['reading']['calibration'];recipient=cal['recipient_outcomes'][0]
                row=[method,train['windows'],outcome['valid_observations'],outcome['learning_presentations'],
                    outcome['delay_edits'],outcome['state'],cal['windows'],recipient['state'],recipient['threshold']]
                writer.writerow(row);table.append(row)
        done=subprocess.run([str(PLOT_PYTHON),'-B',str(ctx.entry),'--render',str(OUT)],capture_output=True,timeout=180,
            creationflags=0x08000000)
        support.need(done.returncode==0 and len(done.stdout)+len(done.stderr)<65536,
            'qualified_renderer_completed:'+done.stderr.decode(errors='replace')[-2000:])
        delay_ms=[ticks/20 for ticks in first['declared_initial_delay_ticks']]
        report=f'''# Проведение пачки 50 мс перед началом аксонного обучения

Исследуется настройка задержек аксонных путей для распознавания временного
паттерна одним нейроном. Генератор подаёт одну пачку из M=4 импульсов;
каждый из четырёх путей проводит весь поток. В рассматриваемой паре опытов
заданы одинаковые неоднородные начальные задержки и учительский сигнал.
В одном варианте изменение задержек разрешено, в другом они заморожены.
Первые наблюдения служат для получения эталонного отклика до обучения.

## Условия и способ анализа

Длительность входного паттерна —50мс, частота вычислений —20000Гц,
окно наблюдения —1,5с. Заданные дополнительные задержки путей составляют
{', '.join(str(v) for v in delay_ms)}мс. Использованы сохранённые результаты
двух завершённых вычислений [1]. Полные первые окна прочитаны по450015
числовых значений каждое; события восстановлены при пересечении уровня0,5.
Чтение выполнялось без нового вычисления модели и без изменения порогов.

На рисунке1 слева приведены входные и выходные события. Ширина полосы
соответствует длительности события. Справа из временных меток каждого
выхода вычтена его заданная дополнительная задержка; метки источника
сохранены. Числа справа от строк указывают количество событий. События
обоих вариантов совпали, поэтому на рисунке показана их общая диаграмма.
Все зарегистрированные события источника и аксонных выходов входят в
показанный интервал0–80мс.

![Входные и выходные импульсы](Figures/source-and-terminal-events.png)

Рисунок1 — События до изменения задержек и их отображение после вычитания
заданных задержек путей. Источник измерений [1].

На входе зарегистрированы четыре импульса, на каждом выходе —пять.
После вычитания заданных задержек временные полосы выходов совпадают.
Эта операция меняет только координаты рисунка. По таким записям пока
нельзя локализовать источник дополнительного импульса в конкретном
участке дерева: нужны наблюдения между последовательными участками
либо отдельные контрольные вычисления.

## Завершение обучения и калибровки

Проверка сохранности пачки отклонила первое наблюдение при получении
эталона. Оба алгоритма завершились до первой операции изменения задержки.
Таблица1 разделяет результат обучения и последовавшую калибровку порога.
Потенциалы и пороги выражены в условных единицах модели.

Таблица1 — Результаты пары опытов

| Вариант | Окна Train | Действительные оценки | Изменения задержек | Состояние Train | Окна Cal | Состояние Cal | Порог, у.е. |
|---|---:|---:|---:|---|---:|---|---:|
| Пластичные задержки | {table[0][1]} | {table[0][2]} | {table[0][4]} | {table[0][5]} | {table[0][6]} | {table[0][7]} | {table[0][8]!r} |
| Замороженные задержки | {table[1][1]} | {table[1][2]} | {table[1][4]} | {table[1][5]} | {table[1][6]} | {table[1][7]} | {table[1][8]!r} |

Программное состояние InvalidObservation означает отклонённое наблюдение;
Confirmed —подтверждённый результат калибровки порога. Изменений задержек
не было. Независимое распознавание целевого и отвлекающих паттернов и
повторная загрузка модели ещё должны быть проверены.

## Вывод

В этой паре опытов обучение остановилось из-за нарушения сохранности
четырёхимпульсной пачки до применения правила изменения задержек.
Происхождение дополнительного импульса остаётся предметом исследования.
Результат относится к одному паттерну и одному набору начальных параметров;
по нему не оценивается общая вероятность ошибки распознавания.

## Источник измерений

[1] Аксонное исследование P8. Два опыта50мс, один получатель, matrix_7,
неоднородные начальные задержки, учительский сигнал: пластичные и
замороженные задержки. Первичные архивы на10.245.1.15:
E:\\Nmsdk-AxoneTimeLearner-Data\\NativeChecks\\p8-local596-n8-span50-r01-hetero-teacher-plastic-01
и p8-local596-n8-span50-r01-hetero-teacher-frozen-01. Полное независимое
чтение —каталог Reviews/p8-full-cohort630-reading-01; разбор первого
наблюдения —Reviews/p8-teacher50-observation731-01. Точные исходные
сводки, идентификаторы и контрольные суммы приведены в Sources и
source-manifest.json этого выпуска.
'''
        (OUT/'Report.md').write_text(report,encoding='utf-8')
        support.save(OUT/'source-manifest.json',dict(source_records=source_rows,producer_root=own['root_commit'],
            producer_bin=own['bin_commit'],existing_cases_only=True,causal_mechanism_established=False))
        from p8_peer_closed_transport import inventory
        files,total=inventory(OUT,32*1024**2,200)
        support.save(OUT/'manifest.json',dict(kind='axone_scientific_descriptive_report',schema_version=1,
            destination=DESTINATION,producer_root=own['root_commit'],producer_bin=own['bin_commit'],files=files,
            models_executed=False,new_experiments=False,causal_mechanism_established=False))
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            report=str(OUT),report_manifest=support.ref(OUT/'manifest.json'),output_bytes=total,
            complete_window_events_shown=True,all_four_delay_shifted_event_trains_equal=True,
            original_diagnoses_unchanged=all(support.record(r['path'])=={k:r[k] for k in ('bytes','sha256')} for r in source_rows))
        support.need(value['original_diagnoses_unchanged'],'source_records_unchanged_after_rendering')
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--render':render(Path(sys.argv[2]))
    else:raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
