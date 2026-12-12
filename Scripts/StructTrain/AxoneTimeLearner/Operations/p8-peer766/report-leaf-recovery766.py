"""Independently pair every765 derivative with native D4, then render the result."""
from contextlib import redirect_stdout
import csv
import io
import itertools
import math
import os
from pathlib import Path
import struct
import subprocess
import sys
from types import SimpleNamespace
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer766-source-01';sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_peer_closed_transport as transport
import p8_leaf_replay_archive as contract
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_LT_recovery766_independent_report' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','compiler_allowed','new_claims_allowed','new_reservations_allowed',
        'parameter_tuning_allowed')),'read_only766')
ctx=support.PeerControl(766,Path(__file__),P,source_files=12)
OUT=D/'Reviews/p8-leaf766-recovery-scientific-01';PRIOR=D/'Reviews/p8-leaf765-recovery-reading-01'
ARCHIVE=D/'NativeChecks'/contract.ATTEMPT
DESTINATION=r'E:\OneDrive\Science\AI\AIMI\Doktorat-AxoneTimeLearner\2026-12-12-P8-LT-recovery'


def binary(v):
    support.need(math.isfinite(v),'finite_scalar');return struct.pack('>d',v)


def render(directory):
    os.environ['MPLCONFIGDIR']=str(ctx.out/'renderer-cache')
    import matplotlib
    support.need(matplotlib.__version__=='3.10.7','qualified_renderer')
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9})
    data=support.read(directory/'plot-data.json');cases=data['late_cases']
    fig,axes=plt.subplots(3,2,figsize=(14,9),sharex=True)
    zoom,zoom_axes=plt.subplots(1,2,figsize=(13,4.5))
    for column,c in enumerate(cases):
        rows=c['rows'];times=[r[1]*1000 for r in rows];onset=c['onset'];theta=onset['threshold']
        top,membrane,potential=axes[:,column]
        for events,level,color in ((c['input_events'],1.,'#2166ac'),(c['output_events'],0.,'#b2182b')):
            top.broken_barh([(e['onset_tick']/20,(e['end_tick']-e['onset_tick'])/20) for e in events],(level,.6),facecolors=color)
        top.set_yticks([.3,1.3],['Выход','Вход']);top.set_ylim(-.2,1.9)
        top.set_title(c['condition']+': '+c['segment'])
        membrane.plot(times,[r[4] for r in rows],color='#333333',lw=1)
        membrane.set_ylabel('Записанный сигнал\nмембраны, у.е.');membrane.axhline(0,color='#888888',lw=.6)
        potential.plot(times,[r[5] for r in rows],color='#e08214',lw=1)
        potential.axhline(theta,color='#238b45',ls='--',label='Порог включения')
        potential.axhline(0,color='#888888',lw=.6);potential.set_ylabel('Восстановленный\nLT-потенциал, у.е.')
        potential.set_xlabel('Время от начала окна, мс');potential.legend(loc='lower right',fontsize=8)
        for ax in (top,membrane,potential):
            ax.set_xlim(37.5,70);ax.axvline(onset['tick']/20,color='#b2182b',ls=':',lw=1);ax.grid(axis='x',alpha=.2)
        ax=zoom_axes[column];selected=[r for r in rows if onset['tick']-30<=r[0]<=onset['tick']+20]
        ax.plot([r[1]*1000 for r in selected],[r[4] for r in selected],color='#333333',label='Записанный мембранный сигнал')
        ax.plot([r[1]*1000 for r in selected],[r[5] for r in selected],color='#e08214',label='Восстановленный LT-потенциал')
        ax.axhline(theta,color='#238b45',ls='--',label='Порог 0,02');ax.axvline(onset['tick']/20,color='#b2182b',ls=':')
        ax.set_title(c['condition']+': '+c['segment']+'; внешний вход равен нулю')
        ax.set_xlabel('Время от начала окна, мс');ax.set_ylabel('Условные единицы модели');ax.grid(alpha=.2);ax.legend(fontsize=8)
    fig.suptitle('Последняя часть пачки и повторное включение LT-зоны\nВнутренний LT-потенциал восстановлен по проверенному правилу, отдельно не измерялся',fontsize=12)
    fig.tight_layout(rect=(0,0,1,.93));zoom.tight_layout()
    for name,picture in (('recovery-context',fig),('threshold-recrossing',zoom)):
        for ext in ('png','svg','pdf'):picture.savefig(directory/'Figures'/(name+'.'+ext),dpi=220)
        plt.close(picture)
    support.save(directory/'renderer.json',dict(python=sys.version,matplotlib=matplotlib.__version__,backend=matplotlib.get_backend()))


def worker():
    value=dict(complete=False,models_executed=False,Native_executed=False,parameter_tuning_performed=False,
        measured_LT_potential_available=False,causal_intervention_performed=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        for n in ('Sources','Tables','Figures'):(OUT/n).mkdir()
        source=C/'p8-peer765-source-01';controller=C/'p8-peer765-aqua3060-01'
        for name in ('owner.json','verification.json'):
            support.need((controller/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
                'Docs/StructTrain/AxoneTimeLearner/Attempts/p8-recovery765-closed/'+name),'exact_closed765_evidence')
        checked=support.read(controller/'verification.json');owner=support.read(controller/'owner.json')
        support.need(support.natural(owner) and owner['process_times']['creation_filetime']=='134415461115704387' and
            checked['complete'] is checked['all_180006_outputs_bit_equal'] is checked['primary_unchanged'] is True,'same_successful765_reading')
        descriptor=support.read(source/'source.json')
        support.need(descriptor['root_commit']=='f09a119553f936bf42e1cc888eb9b5da9b390019' and len(descriptor['files'])==11,'actual765_source')
        for row in descriptor['files']:
            support.need((source/row['name']).read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],row['workspace_path']),'every765_actual_source_Git_blob')
        support.need((source/'protocol.json').read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],descriptor['policy_workspace_path']),
            'same_original765_parameters_and_code_qualification')
        for key in ('reading','parameters'):
            row=checked[key];support.need(support.record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'exact765_'+key)
        original=support.read(checked['reading']['path']);qualified=support.read(checked['parameters']['path'])
        for item in qualified['sources']:
            raw=ctx.blob(C.parent/'nmsdk-axone-sdks/686dbaf1'/item['repository'],item['revision'],item['name'])
            import hashlib
            support.need(dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())==item['record'],'same_source_law_read_independently')
        sealer=support.load('recovery766_sealer',OWN/'Seal-Server15Attempt.py')
        pointer=D/'Seals'/contract.ATTEMPT/'pointer.archive.json'
        args=SimpleNamespace(data_root=D,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',maximum_bytes=1024**3,
            maximum_files=10000,verify_pointer=pointer)
        with redirect_stdout(io.StringIO()):sealer.verify(args)
        before,total=transport.inventory(ARCHIVE,1024**3,10000)
        context=C/'p8-reader607-context-frozen-01';proof=support.read(context/'verification.json')
        support.need(support.record(context/'verification.json')==P['context_proof'] and
            support.record(context/'owner.json')==P['context_owner'] and proof['complete'] is True and
            support.natural(support.read(context/'owner.json')),'qualified607_context')
        import p8_cohort_independent_reading as loader
        loader.load_reader_context(context/'modules',proof['records'])
        from p8_scientific_artifact_reading import Study
        from Scripts.StructTrain.AxoneTimeLearner.framed_artifacts import FramedArtifactReader
        study=Study(ARCHIVE/'native-gate/native/P8ConductionLeafReplayDiagnostic')
        plot=[];comparisons=[];references=[support.ref(controller/'owner.json'),support.ref(controller/'verification.json'),
            checked['reading'],checked['parameters'],support.ref(pointer)]
        for c in original['conditions']:
            name=c['condition'];ref=c['full_derived_trace']
            support.need(support.record(ref['path'])=={k:ref[k] for k in ('bytes','sha256')},'complete765_derived_trace_bytes')
            references.append(ref);record=study.json(name+'.json')['trace'];reader=FramedArtifactReader(study.root/record['path'],record)
            native=csv.reader(reader.lines());native_header=next(native,None)
            expected=['tick','time']
            for number in range(1,4):
                label='Leaf1.Segment'+str(number);expected.extend([label+'_input',label+'_output',label+'_soma_sum_potential'])
                if number<3:expected.extend(['Leaf1.Delay'+str(number)+'_input','Leaf1.Delay'+str(number)+'_output'])
            support.need(native_header==expected,'exact_all_native_columns')
            states=[[0.,0.] for _ in range(3)];history=[[] for _ in range(3)];rows=0
            with Path(ref['path']).open(encoding='ascii',newline='') as stream:
                derived=csv.reader(stream);header=next(derived,None)
                expected=['tick','time']
                for param in qualified['parameters']:expected.extend([param['segment']+'_'+key for key in ('input','actual_output','membrane_sum',
                    'reconstructed_LT_potential','reconstructed_output','conditional_LT_potential')])
                support.need(header==expected,'exact_all_derived_columns')
                for a,b in itertools.zip_longest(native,derived):
                    support.need(rows<30001 and a is not None and b is not None and len(a)==15 and len(b)==20,'both_complete_row_shapes')
                    raw=[float(v) for v in a];saved=[float(v) for v in b]
                    support.need(all(math.isfinite(v) for v in raw+saved) and raw[0]==saved[0]==rows and
                        binary(raw[1])==binary(saved[1]),'same_finite_tick_and_time')
                    for n,param in enumerate(qualified['parameters']):
                        theta=param['threshold'];off=param['threshold_off'];tau=param['time_constant_s'];amp=param['pulse_amplitude']
                        base=2+5*n;target=2+6*n;u,actual,neural=raw[base:base+3]
                        support.need(all(binary(x)==binary(y) for x,y in zip((u,actual,neural),saved[target:target+3])),
                            'all_saved_inputs_outputs_and_membrane_values_match_native')
                        previous,output=states[n];drive=-theta if output>0 else neural
                        potential=previous+(drive-previous)/(tau*20000)
                        if potential>=theta:output=amp
                        elif potential<off:output=0.
                        support.need(binary(potential)==binary(saved[target+3])==binary(saved[target+5]) and
                            binary(output)==binary(saved[target+4])==binary(actual),'independent_every_derived_potential_and_output')
                        states[n]=[potential,output]
                        if 750<=rows<=1400:history[n].append([rows,raw[1],u,actual,neural,potential,output])
                    rows+=1
            support.need(rows==30001,'all30001paired_rows');reader.verification();study.accept_frame(record)
            comparisons.append(dict(condition=name,complete=True,rows=rows,native_scalars_read=rows*15,
                derived_scalars_read=rows*20,outputs_independently_recomputed=rows*3))
            for n,segment in enumerate(c['segments']):
                for onset in segment['onsets']:
                    if onset['onset_after_whole_input_packet']:
                        plot.append(dict(condition=name,segment=segment['segment'],onset=onset,rows=history[n],
                            input_events=segment['actual_input_events'],output_events=segment['actual_output_events']))
        support.need([(c['condition'],c['segment']) for c in plot]==[('A','Leaf1.Segment1'),('B','Leaf1.Segment2')],'actual_two_postpacket_reactivations')
        support.save(OUT/'plot-data.json',dict(derived_LT_potential=True,measured_LT_potential=False,late_cases=plot))
        support.save(OUT/'Sources/independent-comparison.json',dict(complete=True,conditions=comparisons,
            output_scalars=180006,source_law_reused_from_verified_CPP_not_765_function=True,models_executed=False))
        for original_path,name in ((checked['reading']['path'],'recovery-reading.json'),(checked['parameters']['path'],'qualified-parameters.json'),
            (controller/'owner.json','765-owner.json'),(controller/'verification.json','765-verification.json')):
            (OUT/'Sources'/name).write_bytes(Path(original_path).read_bytes())
        with (OUT/'Tables/late-threshold-crossings.csv').open('x',encoding='utf-8-sig',newline='') as stream:
            writer=csv.writer(stream);writer.writerow(['condition','segment','tick','input','last_input_end_tick','delay_after_packet_ms',
                'recorded_membrane_sum','previous_reconstructed_p','reconstructed_p','threshold'])
            for c in plot:
                e=c['onset'];writer.writerow([c['condition'],c['segment'],e['tick'],e['input'],e['last_input_end_before_onset'],
                    (e['tick']-e['last_input_end_before_onset'])/20,e['membrane_sum'],e['previous_reconstructed_potential'],
                    e['reconstructed_potential'],e['threshold']])
        done=subprocess.run([r'C:\Projects\nmsdk-axone-analysis\py313-mpl3107\Scripts\python.exe','-I','-B',str(Path(__file__)),
            '--render',str(OUT)],capture_output=True,timeout=180,creationflags=0x08000000)
        support.need(done.returncode==0,'bounded_renderer:'+done.stderr.decode(errors='replace')[:1000])
        report='''# Повторное включение аксонной LT-зоны после окончания входной пачки

## Модель и вопрос исследования

Разобраны сохранённые два предъявления D4 для паттерна из M=4 импульсов
длительностью 50 мс. Одна отделённая цепь содержит три регенерирующих
сегмента и две задержки. В A воспроизведён полный записанный поток после
общего участка; в B — полный исходный поток генератора. Нейрон-получатель
не вычислялся. Пятый импульс возникает на первом сегменте при A и на втором
при B. Первичный отчёт D4 содержит все события и описание этой проверки [1].

Здесь проверяется, объясняет ли действительное дискретное правило LT-зоны
наблюдаемые выходы при записанном мембранном сигнале. Новых предъявлений
модели, обучения, калибровки и изменения параметров не выполнялось.

Каждый сегмент использует мембранные каналы и интегрирующую LT-зону.
Обычный импульсный генератор остаётся источником основного исследования;
в диагностике использованы его точные записи. Все амплитуды, потенциалы
и пороги выражены в условных единицах модели. Порог LT-зоны сегмента равен
0,02, порог выключения — 0; постоянная времени — 1,44 мс; частота расчёта —
20 кГц. Эти значения взяты из фактической копии цепи.

## Проверенное правило вычисления

В профиль входят два канала мембраны. Их выходы суммируются в том же
порядке при записи мембранного сигнала и при вычислении входа LT-зоны.
Делитель LT-входа равен единице. Это соответствие проверено по типам,
связям, порядку расчёта и исходникам; сумма не подставлялась по одному
сходству имён. LT-зоны аксонных сегментов отличаются от LT-зоны получателя.

Пусть n_t — записанный мембранный сигнал, p_t — потенциал интегратора,
y_t — выход LT-зоны, theta — порог включения, tau — постоянная времени,
f_s — частота расчёта. При включённой стабилизации длительности импульса
используется следующее правило:

    u_t = -theta, если y_(t-1)>0; иначе u_t = n_t;
    p_t = p_(t-1) + (u_t-p_(t-1))/(tau*f_s).

Выход включается при p_t>=theta, выключается при p_t<0 и сохраняется
между этими границами. Исходные p и y после сброса равны нулю. Пока выход
включён, отрицательное воздействие на интегратор завершает импульс.
После выключения интегратор снова получает текущий мембранный сигнал.
Поэтому повторное включение возможно, если положительное воздействие
сохраняется достаточно долго или возникает вновь.

## Полнота численной проверки

Независимо прочитаны все 900030 значений двух первичных трасс. Правило
проверено на всех 180006 выходных значениях трёх сегментов в двух окнах:
побитовое совпадение получено без допуска, сдвига или подбора параметров.
Отдельная проверка сопоставила каждую строку производных файлов с первичной
записью и заново вычислила потенциал и выход, не вызывая функцию первого
читателя. Ошибочное начальное состояние породило 65–67 несовпадений на
последовательность. Первичные данные не изменялись.

Внутренний потенциал p отдельно не записывался. На рисунках он обозначен
как восстановленный по проверенной рекурсии; мембранный сигнал, вход и
выход сегмента являются измеренными в первичном модельном расчёте.

## Возникновение пятого импульса

На рисунке 1 показана последняя часть пачки и последующее поведение двух
сегментов, на которых число событий увеличивается с четырёх до пяти.
Верхний ряд содержит измеренные входные и выходные импульсы, средний —
записанный мембранный сигнал, нижний — восстановленный потенциал LT-зоны.
Вертикальная линия отмечает включение пятого выходного импульса.

![Последняя часть пачки и повторное включение](Figures/recovery-context.png)

*Рисунок 1. После окончания входной пачки положительный мембранный сигнал
снова приводит интегратор к порогу включения.*

К моменту отмеченного перехода внешний вход сегмента равен нулю.
Последний входной импульс закончился за 3 мс до нового включения LT-зоны.
Это не новый импульс на внешнем входе сегмента: повторное включение
порождается его сохраняющейся внутренней динамикой.

На рисунке 2 область повторного пересечения порога увеличена. В обоих
случаях записанный мембранный сигнал в момент включения равен
0,04193955603285471. Восстановленный потенциал за один отсчёт возрастает
с 0,019605763201047975 до 0,020381242118819042 и пересекает порог 0,02.
В предыдущем отсчёте выход равен нулю; интегратор получает мембранный
сигнал, а не отрицательное воздействие стабилизатора.

![Повторное пересечение порога](Figures/threshold-recrossing.png)

*Рисунок 2. Совпадающий численный переход в A.Segment1 и B.Segment2
при разных абсолютных моментах времени.*

Так установлена численная цепочка повторного включения данной LT-зоны.
Источник положительного мембранного хвоста ещё требует отдельного разбора
каналов и обратного воздействия выхода на мембрану. Полученный результат
не выделяет причинный эффект одной ширины импульса, постоянной времени
или одного канала: их независимые вмешательства не выполнялись.

## Смысл для аксонной постановки

Алгоритм настройки задержек в этой паре не работал. Поэтому дополнительное
событие возникает в динамике регенерирующего участка до обучающих изменений.
Принудительное удаление пятого события скрывало бы наблюдаемый эффект.
Для следующей версии следует отдельно исследовать форму импульса,
восстановление возбудимости и обратное воздействие; численный критерий
сохранения событий нужно проверять на полных общих пачках пяти длительностей.

Стандартный мембранный компонент структурно содержит ExcSynapse1 и
InhSynapse1. Аксонный вход в исследованной цепи поступает непосредственно
на ChannelInputs; входящих связей на эти синапсы в профиле нет. Наличие
стандартных дочерних объектов не означает обучения синапсов внутри аксона.
Их динамический вклад здесь отдельно не измерялся. При доработке компонента
это устройство следует сделать явным и проверить отсутствие лишних вкладов.

Два ложных распознавания прежней панели и пятый аксонный импульс остаются
разными результатами. Получатель здесь не вычислялся, связь с ошибками
классификации причинным вмешательством не установлена. Порог классификатора
по просмотренному Test не менялся; для доработанной версии потребуется
заранее зафиксированное независимое подтверждение.

## Источники и пределы

[1] Отчёт 2026-12-12-P8-detached-leaf-D4 в том же каталоге научных материалов.
Первичные полные записи: E:/Nmsdk-AxoneTimeLearner-Data/NativeChecks/
p8-d4-n15-span50-r01-hetero-leaf-replay-01 на 10.245.1.15.

[2] Полное чтение765 и независимая сверка766. Точные исходники, параметры,
контрольные суммы, сравнение и таблица поздних пересечений приведены в
Sources, Tables и source-manifest.json этого выпуска. Полные производные
трассы остаются на .15E в Reviews/p8-leaf765-recovery-reading-01;
их размеры и SHA256 сохранены в источниках. Все выводы относятся к этой
одной цепи, исходному состоянию и заданному паттерну. Полные P8 и P7
не выполнялись; новые широкие матрицы этим разбором не разрешены.
'''
        (OUT/'Report.ru.md').write_text(report,encoding='utf-8')
        support.save(OUT/'source-manifest.json',dict(producer_root=own['root_commit'],producer_bin=own['bin_commit'],sources=references))
        support.save(OUT/'Sources/study-byte-reading.json',study.remaining_bytes())
        files,total=transport.inventory(OUT,32*1024**2,200)
        support.save(OUT/'manifest.json',dict(kind='axone_scientific_LT_recovery_report',schema_version=1,destination=DESTINATION,
            files=files,models_executed=False,measured_LT_potential_available=False,causal_intervention_performed=False,full_P8_accepted=False))
        with redirect_stdout(io.StringIO()):sealer.verify(args)
        support.need(transport.inventory(ARCHIVE,1024**3,10000)[0]==before and
            all(support.record(r['path'])=={k:r[k] for k in ('bytes','sha256')} for r in references) and
            all(support.record(context/'modules'/n)==r for n,r in proof['records'].items()),'primary_derived_and_reader_bytes_unchanged')
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            independent_native_dense_scalars_read=900030,independently_reconstructed_output_scalars=180006,
            report_manifest=support.ref(OUT/'manifest.json'),output_bytes=total,original_and_derived_data_unchanged=True)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value);return 0 if value['complete'] else 1
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--render':render(Path(sys.argv[2]))
    else:raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
