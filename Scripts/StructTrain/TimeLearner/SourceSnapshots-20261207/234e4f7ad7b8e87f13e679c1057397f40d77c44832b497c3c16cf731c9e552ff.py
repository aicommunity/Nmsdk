from pathlib import Path
import json,os,datetime
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');B=R/'Docs/StructTrain/TimeLearner';T=Path(os.environ['TEMP'])
p=B/'RsSearchBudgetAndColdFollowup-20261130.ru.md';s=p.read_text('utf8');old='''Все 11 Python-проверок декларации прошли на .14 без пропусков. Первый
настоящий preflight подтвердил совпадение графа и индивидуальных параметров;
циклический Train начался 30.11.2026 в 17:23:49 UTC. Последовательный
случай следует за ним. Научных результатов этого холодного сравнения ещё нет.
Сохранены прежние 9 часов внутреннего временного бюджета на каждый Train;
ограничение процесса имеет дополнительный запас на завершение.''';new='''Все 11 Python-проверок декларации прошли на .14 без пропусков. Построение
нейрона подтвердило совпадение графа и индивидуальных параметров исходного
состояния. Первый вариант, с одним кандидатом за посещение, завершился
30.11.2026 в 18:20:22 UTC. Причина остановки — предел числа проходов
`maximum_sweeps_exhausted`, а не девятичасовой предел времени.
Последовательный вариант начал обучение в 18:20:22 UTC и пока выполняется.
Окончательного сравнения этих вариантов и результатов их распознавания
ещё нет.

### 1 Результат циклического обхода с одним кандидатом

Каждый из трёх настраиваемых путей получил по восемь поисковых кандидатов.
Всего записаны 24 таких кандидата, 20 повторных проверок предложений
и три измеренных восстановления выбранных состояний. Вместе с исходными
и контрольными измерениями сохранены 102 составные группы, 612 отдельных
проб и 2 203 812 отсчётов. Контроллер выполнил 42 изменения параметров.
Это разные счётчики; складывать их как число независимых обучений нельзя.

| Путь, индекс с нуля | Проверенные длины в поиске | Ошибка времени при L=1, с | Ошибка времени при L=7, с |
|---|---|---:|---:|
| 0 | 1, 1, 2, 3, 4, 5, 6, 7 | −0,480 | −0,468 |
| 1 | 1, 1, 2, 3, 4, 5, 6, 7 | −0,400 | −0,388 |
| 2 | 1, 1, 2, 3, 4, 5, 6, 7 | −0,240 | −0,228 |

Отрицательная ошибка означает, что измеренная вершина закреплённого
импульса приходит раньше опорной вершины. Увеличение длины в проверенном
диапазоне сдвигало её примерно на 2 мс на сегмент; этого изменения было
недостаточно для попадания в заданный временной допуск. Увеличение длины
также уменьшало амплитуду: при L=2 отклонение от собственной исходной
амплитуды составляло около −0,005101, при L=7 — около −0,013716 условной
единицы потенциала модели. У пути 0 отдельно измерено сопротивление
8,090169943749473 МОм при L=1; отклонение амплитуды составило около +0,228145.

Конечные длины равны 1, сопротивления — 86 МОм, число синапсов — 1.
Совместное выполнение условий по времени и амплитуде не подтверждено;
`Exact` не присвоен. Выбор L=1 здесь не означает отсутствия поиска:
при нарушенном временном допуске у всех рассмотренных вариантов правило
сравнения предпочитает амплитуду в допуске амплитуде вне допуска и лишь
затем сравнивает сумму нормированных остатков. Это установленное правило
`Rank`, а не вывод о глобально лучшей структуре.

### 2 Связь размера посещения с прогнозом длины

В текущей реализации прогноз новой длины строится по трём различным
измеренным длинам одного подходящего контекста. После возвращения к пути,
если промежуточные изменения модели сменили эпоху управления, локальные
измерения для такого прогноза очищаются. При одном кандидате за посещение
в этом опыте прогноз не получил трёх подходящих точек; поиск перебирал
ближайшие длины. Повторные проверки сохранённых предложений в конце
не заменяют формирование следующего поискового кандидата.

Следующий отдельный опыт объявлен с четырьмя кандидатами за посещение.
Общий предел восьми поисковых кандидатов на путь, собственные исходные
амплитуды, допуски, исходный нейрон и вычислительная среда сохраняются.
Четыре кандидата оставляют возможность собрать три разные длины и один
дополнительный вариант сопротивления до переключения пути. Получение
трёх пригодных точек и улучшение результата заранее не гарантируются.

Этот опыт ожидает завершения обоих случаев исходной пары и полной
проверки первичных данных первого случая. Он не прерывает последовательное
обучение. Старые измерения не переиспользуются как новое подтверждение
сходимости. До результата сравнения нельзя считать обход с одним
кандидатом дефектным вообще или объявлять задачу физически неразрешимой.

### 3 Технические источники

Первичные данные: внешний архив
`experiments/2026-11-30/Win14-ClassicRs-roundrobin-cold-full-primary-20261130.json`,
SHA256 `55a07e8c7b1481753170eab1f0a1c8ddf14788565e7428a12c4d0d7eae88698a`.
В нём сохранены 7650 файлов, исходники SDK, фактически загруженные
библиотеки и Git-объявление опыта. Полный независимый аудит выполняется
на .4; первоначальный отказ чтения Windows-пути на Linux сохранён,
исправлено только извлечение имени файла в новом запуске аудитора.
Обучение из-за этого не повторяется.

Код: PulseLib `0d001c5cd3d658bd96c6d49efc3bcda8d4fcfdb8`,
`Core/TimeLearner/BoundedTraining.cpp`, функции `Rank`,
`RebaseClassicInputSearch`, `PrioritizeMeasuredLength`;
`Core/TimeLearner/MeasuredLengthSearch.cpp`, `ProposeMeasuredLength`.
Git-объявление следующего опыта: `fc313d18d836f7ee39aaacdb5aab8a0d9741cba5`,
`classic-rs-roundrobin-q4-cold-win14-20261130`.
Полные контрольные суммы и состояния сохранены в
[машиночитаемом реестре](GoalProgress-20261130-RsCausal-Traversal.json).''';assert s.count(old)==1;s=s.replace(old,new);p.write_text(s,'utf8')
p=B/'CurrentStatus-20261130.ru.md';s=p.read_text('utf8');old='''На .14 идёт новый холодный Classic/Rs с циклическим обходом; за ним
объявлен последовательный контроль.''';new='''На .14 циклический Classic/Rs с одним кандидатом за посещение завершён:
проверены длины 1–7, достигнут предел одного прохода; совместные допуски
не выполнены. Последовательный контроль выполняется. Следующий контроль
с четырьмя кандидатами за посещение объявлен отдельно и ждёт завершения
пары и независимого полного аудита. Выявлено взаимодействие частого
переключения путей с очисткой точек, нужных прогнозу следующей длины.
Это пока ограничение проверенного режима, а не доказанная общая ошибка.''';assert s.count(old)==1;s=s.replace(old,new,1);s=s.replace('''На M40 проверяется следующий порядок — короткий поток с целью первой;
Elder архивирует завершённую пару.''','''На M40 короткий поток с целью первой завершён: 1 TP/1 FP/6 TN,
единственный целевой спайк следует через 3,5 мс после последнего импульса.
В этом порядке цель предъявляется после начального сброса. На Elder
тот же порядок проверяется для второго сохранённого состояния.
Обе завершённые пары «непрерывный поток / сброс» уже помещены во внешний
архив; независимое восстановление и полные временные графики ещё нужны.''',1);p.write_text(s,'utf8')
p=B/'README.md';s=p.read_text('utf8');s=s.replace('идут на .14, .8 и .12;','продолжаются на .14, .8 и .12; первый циклический Classic/Rs завершён\nбез достижения совместных допусков, выполняется последовательный контроль;',1).replace('выполняются сопоставимые контроли со сбросом. Первичные данные и','оба сопоставимых контроля со сбросом завершены: досрочный спайк исчез.\nПервичные данные и',1);p.write_text(s,'utf8')
p=B/'ClassicRsShortContinuousTargetLast-20261130.ru.md';s=p.read_text('utf8');s=s.replace('''Причина различия ещё не выделена:
на Elder и M40 запущены сопоставимые проверки того же порядка и интервала
со сбросом между всеми пробами.''','''Для выделения влияния сохранённой динамики на Elder и M40 выполнены
сопоставимые проверки того же порядка и интервала со сбросом между
всеми пробами; результаты этих пар приведены ниже.''',1);s=s.replace('''Архивация новых первичных файлов, временные графики и независимая проверка
непрерывного блока ещё открыты.''','''Первичные данные обеих пар помещены во внешний архив:
`ClassicRs-candidate-short-reset-and-stream-full-primary-20261130.json`
(SHA256 `babafef7bb6257d0e9708e7fa7029988218491708e30b64e6d84dc961542b65e`)
и `ClassicRs-baseline-short-reset-and-stream-full-primary-20261130.json`
(SHA256 `b7929620618c206ba1a5b9261d3ddfafac775a35f82dd90b3e88e90864145c1f`).
Независимое восстановление и временные графики этих пар ещё открыты.

Дополнительный порядок на M40, цель первой: 1 TP/1 FP/6 TN, целевой
спайк в 0,4935 с при последнем импульсе в 0,49 с. Досрочного спайка
на этой цели нет. Здесь цель начинает поток после сброса; её нельзя
считать проверкой распознавания после тех же семи отвлекающих паттернов.
Конечное двухсекундное окно также следует за другим паттерном.
Контролируемое сравнение сброса дано выше при неизменном порядке.''',1);p.write_text(s,'utf8')
p=B/'GoalProgress-20261130-RsCausal-Traversal.json';v=json.loads(p.read_bytes());v['UTC']=datetime.datetime.now(datetime.timezone.utc).isoformat();v['source_root_commit_before_this_update']='6157984c6';
def read(name):
 raw=json.loads((T/name).read_bytes());return json.loads(raw['stdout'])if isinstance(raw,dict)and 'stdout'in raw else raw
v['round_robin_quantum_followup']=dict(closed_first_case=read('tl-cycle-Win14-ClassicRs-roundrobin-cold-full-primary-20261130-resume-check-20261130.json'),search_summary=dict(candidate_records=47,exploration_candidates=24,proposal_rechecks=20,selected_restores=3,measured_lengths_each_input=[1,1,2,3,4,5,6,7],composite_groups=102,native_probes=612,sample_frames=2203812,applied_edits=42,training_outcome='budget_exhausted',reason='maximum_sweeps_exhausted',Exact=False,classification_performed=False),proposal_dependency=dict(minimum_distinct_lengths=3,local_measurements_cleared_on_intervening_epoch_change=True,quantum_one_prevents_this_context_fit_in_observed_run=True,global_algorithm_failure_not_claimed=True),independent_audit_r1=read('tl-cycle-Win14-ClassicRs-roundrobin-cold-independent-full-audit4-20261130-bounded-readback-20261130.json'),independent_audit_r2_dispatch=read('tl-cycle-Win14-ClassicRs-roundrobin-cold-independent-full-audit4-20261130-r2-dispatch-20261130.json'),quantum4_dispatch=read('tl-cycle-classic-rs-roundrobin-q4-cold-win14-20261130-hidden-dispatch-20261130.json'),quantum4_state=read('tl-cycle-classic-rs-roundrobin-q4-cold-win14-20261130-status-after-queue-20261130.json'),new_Train_quantum4_started=False,sequential_control_still_running=True)
v['short_continuous_target_first']=dict(baseline=read('tl-cycle-rs-baseline-short-continuous-target-first-m40-20261130-resume-check-20261130.json'),candidate=read('tl-cycle-rs-candidate-short-continuous-target-first-elder11-20261130-status-after-queue-20261130.json'),baseline_rotation_analysis_dispatch=read('tl-cycle-Rs-baseline-short-target-first-last-order-analysis-m40-20261130-dispatch-20261130.json'),first_target_reset_required=True,full_order_matrix_not_claimed=True)
v['short_matched_reset_primary_archives']=dict(candidate=dict(catalogue='experiments/2026-11-30/ClassicRs-candidate-short-reset-and-stream-full-primary-20261130.json',sha256='babafef7bb6257d0e9708e7fa7029988218491708e30b64e6d84dc961542b65e',members=6543,expanded_bytes=907883474,independent_restore_pending=True),baseline=read('tl-cycle-ClassicRs-baseline-short-reset-and-stream-full-primary-20261130-bounded-readback-20261130.json'))
v['fleet_at_resumption']=json.loads((T/'timelearner-fleet-resume-20261130.json').read_bytes());assert v['accepted_stages']==[0]and not v['goal_complete'];p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+chr(10),'utf8')
print('Updated 5 maintained documents; no heavy data included.')
