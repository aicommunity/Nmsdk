"""Independently verify763 archive/ledger, then publish saved D4 observations."""
from contextlib import redirect_stdout
import csv
import io
import json
import math
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from types import SimpleNamespace
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer764-source-01';sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_peer_closed_transport as transport
import p8_leaf_replay_archive as contract
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_D4_independent_archive_and_report764' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','compiler_allowed','new_claims_allowed','new_reservations_allowed',
        'quantity_commit_allowed')),'independent_read_only764')
ctx=support.PeerControl(764,Path(__file__),P,source_files=11)
OUT=D/'Reviews/p8-leaf764-scientific-report-01';PRIOR=D/'Reviews/p8-leaf763-closed-archive-01'
ARCHIVE=D/'NativeChecks'/contract.ATTEMPT
DESTINATION=r'E:\OneDrive\Science\AI\AIMI\Doktorat-AxoneTimeLearner\2026-12-12-P8-detached-leaf-D4'


def render(directory):
    os.environ['MPLCONFIGDIR']=str(ctx.out/'renderer-cache')
    import matplotlib
    support.need(matplotlib.__version__=='3.10.7','qualified_renderer')
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9})
    data=support.read(directory/'events.json');conditions=data['conditions']
    xmax=math.ceil(max(e['end_tick']/20 for c in conditions for s in c['sites'] for key in ('input_events','output_events') for e in s[key])/5)*5+3
    fig,axes=plt.subplots(1,2,figsize=(14,8),sharey=True)
    names=[]
    for s in conditions[0]['sites']:names.extend([s['path']+' — вход',s['path']+' — выход'])
    for ax,c,title in zip(axes,conditions,('A: записанный вход после общего участка','B: записанный исходный поток генератора')):
        for n,s in enumerate(c['sites']):
            for offset,key in enumerate(('input_events','output_events')):
                events=s[key];row=2*n+offset
                changed=offset==1 and s['pulse_count_changed']
                ax.broken_barh([(e['onset_tick']/20,(e['end_tick']-e['onset_tick'])/20) for e in events],
                    (row-.25,.5),facecolors='#b2182b' if changed else '#2166ac')
                ax.text(xmax-.4,row,str(len(events)),ha='right',va='center')
        ax.set_yticks(range(10),names);ax.set_xlim(0,xmax);ax.set_ylim(9.7,-.7)
        ax.set_title(title);ax.set_xlabel('Время от начала окна, мс');ax.grid(axis='x',alpha=.2)
    fig.suptitle('Одна и та же отделённая цепь: три регенерирующих сегмента и две задержки\nКрасным выделен выход участка, на котором число импульсов увеличилось',fontsize=12)
    fig.tight_layout(rect=(0,0,1,.92))
    for ext in ('png','svg','pdf'):fig.savefig(directory/'Figures'/('leaf-events.'+ext),dpi=220)
    plt.close(fig)
    support.save(directory/'renderer.json',dict(python=sys.version,matplotlib=matplotlib.__version__,backend=matplotlib.get_backend()))


def worker():
    value=dict(complete=False,models_executed=False,Native_executed=False,new_reservations_created=False,
        new_claims_created=False,quantity_commit_performed=False,causal_mechanism_established=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        for n in ('Sources','Tables','Figures'):(OUT/n).mkdir()
        control=C/'p8-peer763-aqua3060-01';owner=support.read(control/'owner.json');checked=support.read(control/'verification.json')
        support.need(support.natural(owner) and checked['complete'] is checked['quantity_settled'] is True and
            owner['process_times']['creation_filetime']=='134415447536272288' and
            checked['producer_root']=='abc03662818ace4a9c9b1c12966c592dff18a847','closed_original763')
        source=C/'p8-peer763-source-01';descriptor=support.read(source/'source.json')
        support.need(descriptor['root_commit']==checked['producer_root'] and descriptor['bin_commit']==checked['producer_bin'] and
            len(descriptor['files'])==10,'actual763_source')
        for row in descriptor['files']:
            support.need((source/row['name']).read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],row['workspace_path']) and
                support.record(source/row['name'])=={k:row[k] for k in ('bytes','sha256')},'every763_executed_source_Git_blob')
        references=[support.ref(control/'owner.json'),support.ref(control/'verification.json')]
        sealer=support.load('independent764_sealer',OWN/'Seal-Server15Attempt.py')
        pointer=D/'Seals'/contract.ATTEMPT/'pointer.archive.json'
        args=SimpleNamespace(data_root=D,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',maximum_bytes=1024**3,
            maximum_files=10000,verify_pointer=pointer)
        with redirect_stdout(io.StringIO()):sealer.verify(args)
        saved=support.read(pointer);status=contract.terminal(ARCHIVE)
        support.need(status==saved['status']==checked['archive_status'] and saved['total_bytes']==checked['archive_bytes'] and
            status['baseline_A_equivalent'] is status['B_executed'] is status['independent_reading_complete'] is True,
            'same_complete_archived_D4_not_full_P8')
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        pool=DiskCapacity(C/'bound-runtime-control-primary-capacity-v1');ticket=support.read(ARCHIVE/'first-native-claim.json')['capacity_admission']['ticket']
        with sqlite3.connect((pool.directory/'capacity.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=10) as db:
            db.row_factory=sqlite3.Row;row=db.execute('SELECT * FROM allocations WHERE token=?',(ticket['token'],)).fetchone()
            support.need(row is not None and row['attempt_id']==contract.ATTEMPT and row['state']=='committed' and
                row['actual']==saved['total_bytes'] and json.loads(row['closure_record'])==saved and
                json.loads(row['ticket_record'])==support.record(row['ticket_path']),'same_original759_ticket_read_only')
            ledger=dict(complete=True,token=row['token'],attempt_id=row['attempt_id'],actual_bytes=row['actual'],
                state=row['state'],database_mode='read_only',quantity_commit_performed=False)
        support.save(OUT/'Sources/ledger-reading.json',ledger)
        audit=ARCHIVE/'independent-reading';data=support.read(audit/'independent-reading.json')
        support.need(support.record(audit/'independent-reading.json')==contract.READING and data['complete'] is True,
            'exact_accepted_full762_observations')
        for original,target in ((audit/'independent-reading.json','events.json'),(pointer,'Sources/pointer.archive.json'),
            (control/'owner.json','Sources/763-owner.json'),(control/'verification.json','Sources/763-verification.json'),
            (audit/'reader-owner.json','Sources/762-owner.json'),(audit/'verification.json','Sources/762-verification.json'),
            (ARCHIVE/'native-gate/native/P8ConductionLeafReplayDiagnostic/study.json','Sources/study.json'),
            (PRIOR/'archive-controls.json','Sources/archive-controls.json')):
            (OUT/target).write_bytes(original.read_bytes());references.append(support.ref(original))
        with (OUT/'Tables/events.csv').open('x',encoding='utf-8-sig',newline='') as stream:
            writer=csv.writer(stream);writer.writerow(['condition','site','channel','ordinal','onset_tick','end_tick','onset_ms','end_ms','peak_model_units','right_censored'])
            for c in data['conditions']:
                for s in c['sites']:
                    for channel in ('input','output'):
                        for n,e in enumerate(s[channel+'_events']):writer.writerow([c['condition'],s['path'],channel,n,
                            e['onset_tick'],e['end_tick'],e['onset_tick']/20,e['end_tick']/20,e['peak'],e['right_censored']])
        with (OUT/'Tables/site-counts.csv').open('x',encoding='utf-8-sig',newline='') as stream:
            writer=csv.writer(stream);writer.writerow(['condition','site','input_pulses','output_pulses','count_changed','right_censored'])
            for c in data['conditions']:
                for s in c['sites']:writer.writerow([c['condition'],s['path'],s['input_pulse_count'],s['output_pulse_count'],s['pulse_count_changed'],s['any_right_censored']])
        python=Path(r'C:\Projects\nmsdk-axone-analysis\py313-mpl3107\Scripts\python.exe')
        done=subprocess.run([str(python),'-I','-B',str(Path(__file__)),'--render',str(OUT)],capture_output=True,timeout=180,creationflags=0x08000000)
        support.need(done.returncode==0,'bounded_renderer:'+done.stderr.decode(errors='replace')[:1000])
        report='''# Проведение полного потока в отделённой аксонной цепи

## Вопрос исследования и модель

В ранее записанном опыте с паттерном из M=4 импульсов длительностью 50 мс
общий регенерирующий участок сохранял четыре импульса, а первый сегмент
каждой из четырёх последующих ветвей создавал пятый [1]. Проверялось,
сохраняется ли это поведение в отделённой копии одной ветви и исчезает ли
оно при подаче исходного потока генератора вместо потока после общего
участка. Проверка не обучает нейрон и не оценивает классификацию.

Цепь содержит три регенерирующих сегмента и два промежуточных элемента
задержки. Сегменты используют существующую мембранную и пороговую динамику;
внутри аксонов синапсы не добавлены. В основной постановке источник — обычный
генератор импульсов, каждый путь получает весь поток. В этой диагностике
точно воспроизводятся уже записанные полные сигналы на двух границах.
Нейрон-получатель и общий участок из вычисляемой сети исключены.
Геометрия, параметры мембран и задержек отделённой копии сохранены.
Амплитуды, потенциалы и пороги выражены в условных единицах модели.

## Два предъявления и контроль воспроизведения

A — полная запись входа первого сегмента ветви после общего участка.
B — полная запись выхода исходного генератора. Каждый поток содержит
30001 значение при частоте 20 кГц: окно длится 1,5 с. Временная форма
сигнала не восстанавливается по номерам импульсов; используются все
записанные значения binary64. Между предъявлениями явно сбрасывается
динамика той же копии цепи. Обучающих изменений и подбора параметров нет.

Перед интерпретацией B требовалось полное совпадение A с прежней записью
той же ветви. Независимое чтение подтвердило совпадение всех 450015
значений: времени, входов, выходов и суммарных потенциалов трёх сегментов
и двух задержек. Допуск и сдвиг трасс не использованы. B выполнено после
этого контроля. Всего проверены 60002 входных значения и 900030 значений
двух трасс; изменение одного скаляра на 1 ULP в памяти читателя обнаружено.

Событие — непрерывный участок сигнала строго выше 0,5 условной единицы.
Сохраняются все события, в том числе дополнительные. Ни одно событие не
отбрасывается для сопоставления с целевым паттерном.

## Измеренные импульсы

На рисунке 1 показаны входы и выходы всех пяти участков в обоих предъявлениях.
Каждая короткая полоса охватывает длительность одного измеренного импульса;
число справа показывает полное количество событий. Красным выделены выходы
сегментов, на которых количество увеличилось. Изображён интервал всех
событий; полное окно 1,5 с сохранено в первичных трассах.

![Входы и выходы отделённой цепи при двух полных потоках](Figures/leaf-events.png)

*Рисунок 1. Дополнительный импульс возникает на первом сегменте при A
и на втором сегменте при B.*

| Участок | A: вход → выход | B: вход → выход |
|---|---:|---:|
| Первый регенерирующий сегмент | 4 → 5 | 4 → 4 |
| Первая задержка | 5 → 5 | 4 → 4 |
| Второй регенерирующий сегмент | 5 → 5 | 4 → 5 |
| Вторая задержка | 5 → 5 | 5 → 5 |
| Третий регенерирующий сегмент | 5 → 5 | 5 → 5 |

В A вход первого сегмента имеет начала импульсов на отсчётах 28, 862,
948 и 1032; его выход — на 35, 869, 955, 1039 и 1119. В B начала входных
импульсов равны 21, 855, 938 и 1021; первый сегмент выдаёт четыре события
на 28, 862, 948 и 1032. После первой задержки второй сегмент B выдаёт
события на 135, 969, 1055, 1139 и 1219. Один отсчёт равен 0,05 мс.
Полные начала, окончания, амплитуды и признаки обрезания приведены в Tables.
Ни одно событие в обоих предъявлениях не обрезано правой границей окна.

Таким образом, подача исходного потока непосредственно в отделённую цепь
сохраняет четыре события на первом сегменте, но не устраняет пятый импульс
на выходе всей цепи. Наблюдаемое увеличение числа событий переносится
на следующий регенерирующий сегмент. Оба элемента задержки в этих двух
предъявлениях сохраняют количество полученных импульсов.

## Что установлено и чего эта проверка не различает

Эквивалентность A показывает, что для воспроизведения измеренной трассы
данной ветви достаточно записанного входа и исходных параметров отделённой
копии. Присутствие остальных ветвей и нейрона-получателя в вычисляемом
графе для этого результата не требуется. Это вывод для одной заданной
цепи, паттерна и начального состояния, а не для всех моделей аксона.

A и B различаются полной временной формой сигнала: меняются начала,
длительности и история воздействия. Пара не выделяет отдельно ширину
импульса, свойства восстановления мембраны либо пороговую динамику.
Поэтому механизм появления пятого события не считается доказанным.
Потребуются разбор сохранённых мембранных трасс и параметров, затем
минимальная проверка, различающая конкретные оставшиеся гипотезы.
Нельзя исправлять результат удалением дополнительного события или
скрытым распределением импульсов по номерам между путями.

Нейрон-получатель здесь не вычислялся. Пятый аксонный импульс не является
измерением нескольких ответов нейрона или ложного распознавания. Связь
этих признаков изучается отдельно на полной сохранённой тестовой панели.

## Полнота и воспроизводимость

Выполнена одна заранее объявленная условная пара предъявлений, без повторов,
Train, Cal и Test. Процессы закрылись штатно, без принудительного завершения.
Архив содержит оба полных потока, все трассы, исходники запуска, параметры,
бинарники и независимое чтение. В отдельной проверке прочитаны все архивные
байты и исходная запись учёта объёма данных; новая резервация не выдавалась.
Полная программа P8 и матрица P7 этим исследованием не завершены.

## Источники

[1] Сохранённые пассивные наблюдения D1, независимое чтение743 и отчёт
2026-12-12-P8-passive-conduction-D1 в том же каталоге научных материалов.

[2] D4: E:/Nmsdk-AxoneTimeLearner-Data/NativeChecks/
p8-d4-n15-span50-r01-hetero-leaf-replay-01 на 10.245.1.15.
Закрытый запуск760, независимое чтение762, архив763 и независимая проверка764.
Точные источники, указатель архива, контрольные суммы и таблицы сохранены
в Sources, Tables и source-manifest.json этого выпуска.
'''
        (OUT/'Report.ru.md').write_text(report,encoding='utf-8')
        support.save(OUT/'source-manifest.json',dict(producer_root=own['root_commit'],producer_bin=own['bin_commit'],sources=references))
        files,total=transport.inventory(OUT,32*1024**2,200)
        support.save(OUT/'manifest.json',dict(kind='axone_scientific_D4_report',schema_version=1,destination=DESTINATION,files=files,
            models_executed=False,causal_mechanism_established=False,full_P8_accepted=False))
        with redirect_stdout(io.StringIO()):sealer.verify(args)
        support.need(all(support.record(r['path'])=={k:r[k] for k in ('bytes','sha256')} for r in references),'all_original_sources_unchanged')
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            independent_closed_archive_verified=True,original759_quantity_ledger_verified=True,archive_bytes=saved['total_bytes'],
            report_manifest=support.ref(OUT/'manifest.json'),output_bytes=total)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value);return 0 if value['complete'] else 1
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--render':render(Path(sys.argv[2]))
    else:raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
