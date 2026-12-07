from pathlib import Path
import json,os,datetime,collections
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');T=Path(os.environ['TEMP']);D=R/'Docs/StructTrain/TimeLearner'
def read(name):
 r=json.loads((T/(name+'.json')).read_bytes());assert r['rc']==0;return json.loads(r['stdout'])
models={ip:read('tl-cycle-frozen-33-actual-model-and-counts-'+ip+'-20261130')for ip in ['8','14']}
cp={'kind':'timelearner_closed_cadence_COn_and_fourth_progress','schema_version':1,'UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'goal_complete':False,'accepted_stages':[0],'stages_1_to_12':'partial; acceptance requirements unchanged','recorded_by_root_commit':'59349b9979553a09a68694ebbe2c7e39e48a6802','PulseLib':'0d001c5cd3d658bd96c6d49efc3bcda8d4fcfdb8','Rdk':'33e9b664306b49ad93d2fd7886c249f1026407fa','Bin':'402867ffcf2b9d6fc145bbe5e16f016e15269054','heavy_data_policy':'External M40 archive; disk2tb for declared retained data/cache. No primary binaries or figures added to Git.','frozen_33_condition_matrices':{},'C_On':{},'fourth_history':{},'windows_hidden_controller':{},'pending':[]}
for ip,v in models.items():
 cp['frozen_33_condition_matrices'][ip]=dict(model=v['model'],counts_by_phase=v['counts_by_phase'],new_foils=v['new_foils'],all16_first_trials_preserved=v['all16_first_trials_preserved'],catalogue=v['terminal']['catalogue'],receipt=v['terminal']['receipt'],independent_positive_holdout=False,training_completion_claimed=False)
for ip in ['12','17']:
 r=read('tl-cycle-COn-recognition-result-'+ip+'-20261130');s=read('tl-cycle-COn-converted-state-'+ip+'-20261130');maps=read('tl-cycle-COn-measured-C-map-inventory-'+ip+'-20261130');audit=read('tl-cycle-COn-full-primary-audit-closed-'+ip+'-20261130');states=s['actual_C'];cp['C_On'][ip]=dict(original_Train_job='classic-nsgen-con-jump12-20261130-r2'if ip=='12'else'branch-nsgen-con-m40-20261130-r2',training_outcome='budget_exhausted',completed_boundary=False,parameters=states['params'],final_membrane_scales=states['membrane_scales'],final_dormant_membrane_scales=states['dormant_membrane_scales'],full_primary_audit=audit['terminal.json']['full_primary_audit'],source_stopped_package=maps['source'],retained_C_map_inventory=maps,scale_map_occurrences_are_not_independent_interventions=True,recognition=r['result.json'],recognition_terminal=r['terminal.json'],actual_native_conversion='completed; physical roundtrip verified',original_high_threshold_is_not_a_silent_success=True,independent_holdout=False)
for ip in ['14','8']:
 cp['windows_hidden_controller'][ip]=read('tl-cycle-hidden-controller-proof-result-'+ip+'-20261130')
cp['fourth_history']['8']=dict(native_conditions=14,reused_960_tick_references=2,completed_native=True,all14_common_five_histories_and_pre_fourth_prefixes_preserved=True,catalogue=dict(relative='experiments/2026-11-30/ClassicNsGen-fourth-history-14-native-conditions-Win8-primary-20261130.json',size=1214,sha256='540732e7c89dcda131377dc135923fb962e583ee46b1a93b2eaec0bd1ea362fe'),original_33_case_Git_bundles_supplemented=True,independent_reader_pending=True)
cp['fourth_history']['14']=dict(native_conditions=14,reused_960_tick_references=2,completed_native=True,completed_UTC='2026-11-30T15:42:37.079316+00:00',common_history_analysis='running',job='classic-nsgen-cap32-win14-fourth-analysis-primary-20261130')
cp['mechanism_Ns_1_to_32']=dict(native_probes_reaudited=12,numerical_refusals_at_64=2,refusals_are_not_physical_infeasibility=True,measured_Ns=[1,2,4,8,16,32],actual_input_and_time_samples_equal=True,single_factor_jobs_verified=True,closed_figure_cache='Y:/Nmsdk-StructTrainExpData/cache/timelearner/Gen-Ns-one-to32-independent-analysis4-20261130/index.html',png=14,svg=14,manually_inspected_png=['classic-one-to32-normalized.png','branch-one-to32-normalized.png','classic-Ns32.png','branch-Ns32.png'],visual_acceptance_complete=False,catalogue=dict(relative='experiments/2026-11-30/Gen-Ns1-to32-independent-analysis4-20261130.json',size=1603,sha256='1bb52d1f1e5075608f59f86d103b39e581fd870e13084c192344f17f5df7d430'),peak_assignment_validity_not_promoted=True)
cp['disk2tb_offload']=dict(completed=True,job='M40-closed-ClassicNs-geometry2-to-Data2-20261130-r2',source_removed_only_after_byte_verified_archive_and_restore=True,source_bytes=862069126,destination='/mnt/disk2tb/Nmsdk-StructTrainExpData/retained/timelearner/M40-ClassicNsGen-geometry2-20261130/bundle',canonical_archive_unchanged=True,storage_id='53aa6baa-14da-4688-b16c-7bbd52b8dae3',resource_ledger_capacity_not_bypassed=True)
cp['fleet']=json.loads((T/'tl-fleet-science-final-cycle-20261130.json').read_bytes())
cp['failed_attempts_preserved']=[dict(scope='C-On conversion metadata controller',reason='held sole resource slot before Native runner reservation',resolution='fresh r2 attempt releases metadata reservation before production Native reservation; no Train repeated'),dict(scope='C-On complete primary archive declaration',reason='duplicate read reservation for Python source also included in archive roots',resolution='fresh r2 uses production coalesce_resource_requests; no model run repeated'),dict(scope='Win14 matrix independent reader4 first attempt',reason='watchdog interruption; original condition not retained, not a proven primary-data or Git mismatch',resolution='fresh r2 reuses closed restore with full byte verification and explicit watchdog diagnostics')]
cp['pending']=['Independent final read of Win14 33 conditions and all36 control Git bundles (r2 running).','Independent read of both fourth-history archives; full per-probe classifications and final positive controls.','Complete primary archive publication of C-On Train/conversion/Test; independent restore and Soma/LT figures.','Determine measured C contexts and residuals per logical group; final selected C0 is not evidence of absent C interventions.','Remainder of visual QA and DOCX revision6; no claim that current caches are publication ready.','Remaining plan stages1–12 and full mode/physics matrix; N1/Rs C-On science not yet run.']
(D/'GoalProgress-20261130-ClosedCadence-COn-Fourth.json').write_text(json.dumps(cp,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
report='''# Classic/Ns: порядок предъявления, интервалы и дополнительные паттерны, 30.11.2026

Проверены две сохранённые модели Classic с настройкой числа синапсов Ns.
В обеих исходное обучение остановлено по бюджету. Последующие реальные
прогоны подтверждают ответы фиксированных моделей; они не подтверждают Exact
и не превращают диагностическое состояние в завершённое обучение.
Число импульсов M=4; исходный целевой паттерн имеет длительность480 мс
между первым и последним импульсом. Частота2000 Гц.

## Модели и смысл сравнения

| Модель | L по входам | Ns по входам | Порог LT | Лимит кандидатов на вход |
|---|---|---|---|---|
| Базовая | 1,1,28,1 | 1,1,4,1 | 0,015612446233191926 | 8 |
| С расширенным бюджетом | 45,1,1,1 | 1,1,1,1 | 0,012765548843211696 | 32 |

Во всех входах Rs=86 МОм. Обозначение `cap32` в именах заданий означает
`maximum_candidates_per_input=32`, а не32 синапса. Допуски обучения
сохранены: амплитудный1e-5, временной0,02с. Это разные обученные состояния;
сопоставление результатов на разных Windows runtime не объявляется
изолированной причинной оценкой единственного параметра бюджета.

## Полная сводка замороженных проверок

Для каждой модели выполнены32 условия:8 циклических сдвигов исходной
восьмёрки, два интервала предъявления и два режима сброса. В первой пробе
каждого условия выполнен Reset. Затем либо сбрасывается физическая динамика
перед каждым паттерном, либо продолжается непрерывный поток. Целевой паттерн
побывал на каждой позиции. Это8 циклических сдвигов, а не все8! перестановок.
Длинное окно до следующего паттерна —2с. Короткое определяется последним
входным событием всей исходной восьмёрки плюс0,2с. Последняя проба включает
не менее2с наблюдаемой тишины после своего последнего входа.

| Условия, по8 сдвигов | Базовая, TP/FP/FN/TN | Лимит32, TP/FP/FN/TN |
|---|---|---|
| Длинный интервал, Reset перед пробой | 1/3/0/4 во всех8 | 1/4/0/3 во всех8 |
| Длинный интервал, непрерывная динамика | 1/3/0/4 во всех8 | 1/4/0/3 во всех8 |
| Короткий интервал, Reset перед пробой | 1/3/0/4 во всех8 | 1/4/0/3 во всех8 |
| Короткий интервал, непрерывная динамика | 1/4/0/3 в7; 1/3/0/4 в1 | 1/5/0/2 в7; 1/4/0/3 в1 |

Для16 пар «тот же интервал и порядок, Reset/непрерывный поток» фактический
первый отклик совпал с абсолютным допуском1e-12. Это проверка записанного
отклика первой пробы; равенство скрытого состояния всех компонентов из неё
не выводится. Полные окна, события LT и неизменность модели проверяются
production-аудитом, а не внешним видом рисунков.

Отдельное условие содержит исходный target и26 новых отвлекающих паттернов:
три межимпульсных интервала независимо умножаются на0,5/1/1,5, исходная
комбинация исключена из foils. У базовой модели получены1 TP,19 FP,0 FN,7 TN;
у модели с лимитом32 —1 TP,14 FP,0 FN,12 TN. Новые отрицательные примеры
проверяют разделимость, но исходный положительный пример не является
независимой положительной выборкой. Ни одна из этих серий не дала8/8.

## Проверка роли четвёртого импульса

Базовая модель выдаёт целевой ответ до четвёртого импульса. Для проверки
этого ограничения проведены14 новых условий: семь положений четвёртого
импульса280,320,360,400,440,520,560 мс от первого, каждое со сбросом и
с продолжением динамики. Положение480 мс повторно не рассчитывалось:
использованы уже выполненные две пробы соответствующего порядка.

До проверяемого паттерна во всех случаях предъявлены те же пять паттернов.
Первые три импульса проверяемого паттерна сохранены. Изменённый паттерн
помечен foil; исходный target подан последним как положительный контроль.
Для всех14 условий production-анализ подтвердил равенство пяти полных
предшествующих откликов и всех записанных сигналов/событий до первого
различающегося четвёртого входа с допуском1e-12. Полные окна сохранены;
обрезанные сравнения не используются для подсчёта TP/FP.
Это направленная причинная проверка текущей модели, а не новый холодный
Train на исторических паттернах другой длительности. Подробная оценка
каждой изменённой пробы и независимое повторное чтение архива ещё открыты.

Такие же14 нативных условий модели с лимитом32 завершены; анализ общей
истории и первичный архив готовятся отдельно. Результаты базовой модели
не переносятся на эту модель по сходству названия алгоритма.

## Проверяемые источники и ограничения готовности

Компактный [реестр](GoalProgress-20261130-ClosedCadence-COn-Fourth.json)
содержит полные model revisions, счётчики всех64 cadence-условий,
SHA каталогов и сведения об оставшихся проверках. Каталоги находятся
в `experiments/2026-11-30/` внешнего `Nmsdk-StructTrainExpArchive`:

- `ClassicNsGen-32-cadence-and-new-foils-Win8-primary-20261130.json`;
- `ClassicNsGen-cap32-32-cadence-and-new-foils-Win14-primary-20261130.json`;
- `ClassicNsGen-fourth-history-14-native-conditions-Win8-primary-20261130.json`.

Первый комплект независимо восстановлен на .4: проверены все33 условия,
283 полных наблюдения,16 пар первых откликов и фактически загруженные DLL.
Его исходный архив не содержал отдельных Git bundles всех33 cases;
они дополнительно сохранены в архиве четвёртого импульса. Для комплекта
cap32 bundles всех36 управляющих репозиториев включены сразу; независимый
reader .4 выполняется отдельной попыткой после прерывания watchdog.
Прерывание анализа не потребовало нового нативного расчёта.

Полная галерея Soma/LT для этих новых матриц и её визуальная приёмка ещё
не закрыты. Эти данные пока не объявляются завершённой редакцией DOCX.
Августовские наблюдения4/8–6/8 в исходном протоколе сохраняют свой статус;
новые проверки другого порядка и интервалов их не отменяют.
'''
(D/'ClassicNsGenFrozenCadence-20261130.ru.md').write_text(report,'utf8')
p=D/'CurrentStatus-20261130.ru.md';text=p.read_text('utf8');pos=text.index('\n')+1;intro='''
Последний срез: [завершённые cadence/C-On/четвёртый импульс](GoalProgress-20261130-ClosedCadence-COn-Fourth.json)
и [научная сводка Classic/Ns](ClassicNsGenFrozenCadence-20261130.ru.md).
Обе серии по33 замороженных условия завершены. В коротком непрерывном
потоке у7 из8 сдвигов добавляется FP; на26 новых foils базовая модель дала
19 FP/7 TN, модель с лимитом32 кандидата —14 FP/12 TN. Target обнаружен
в обоих случаях; независимой положительной выборки и Exact нет.

C-On Classic/Ns и Branch/Ns завершили Train по бюджету, полный аудит,
настоящий перенос модели, подтверждение порога и отдельный frozen Test.
Итог обоих —1 TP/6 FP/0 FN/1 TN. Выбраны исходные L и C0; в сохранённой
истории имеются нативные свидетели промежуточных масштабов0,75 и1,25,
поэтому C-поиск не объявляется отсутствовавшим только по конечному C0.
На .8 и .14 завершены по14 условий изменения четвёртого импульса;
для базовой модели все14 сравнений общей истории и причинного префикса
прошли. Независимые чтения, новые галереи и оставшиеся режимы открыты.

Окно родительского Windows-контроллера действительно могло прерывать
серию при закрытии. Новый запуск через pythonw проверен на .14 и .8;
прежнее окно .14 скрыто без остановки процесса, после чего серия завершилась.
На disk2tb реально перенесена проверенная копия геометрии2 Classic/Ns,
862069126 байт исходного рабочего дерева; основной архив сохранён.
Полностью принят только этап0; требования этапов1–12 не сокращены.

Ниже сохранены более ранние срезы этого дня.

''';p.write_text(text[:pos]+intro+text[pos:],'utf8')
p=D/'CapacitanceModeAdmission-20261130.ru.md';p.write_text(p.read_text('utf8')+'''
## Завершённые научные прогоны и перенос

Поздний срез30.11: Classic/Ns на .12 и Branch/Ns на M40 выполнили
по62 логические группы /372 нативных предъявления /1339572 отсчёта.
Оба завершились `budget_exhausted` с `maximum_sweeps_exhausted`;
в конечной модели L=1 и Ns=1 на всех входах, масштаб активных и
неактивных C равен1. Полный первичный аудит и настоящий нативный
физический roundtrip прошли. В исторических данных сохранены фактические
свидетели C=0,75 C0 и C=1,25 C0. Число копий карты C в пакете не является
числом независимых вмешательств; требуется сводка по логическим группам.

После реальной установки выбранного Same-Matrix порога
0,015805019498043027 и его подтверждения отдельный frozen Test в обоих
случаях дал1 TP,6 FP,0 FN,1 TN. Высокий исходный порог100 давал полное
молчание0 TP/0 FP/1 FN/7 TN; его формальная точность7/8 не считается
успешной детекцией. Эти C-On варианты не проходят условие включения
в семейство работающих алгоритмов отчёта TP≥1/TN≥2. Исходный отрицательный
результат сохраняется. N1/Rs C-On ещё не проверен научным Train.
См. [реестр текущих источников](GoalProgress-20261130-ClosedCadence-COn-Fourth.json).
''','utf8')
p=R/'AGENTS.md';p.write_text(p.read_text('utf8')+'''
# Резервирование фаз и диагностика наблюдателей

Перед составным удалённым запуском прочитать quantity-capacity выбранного
реестра. У .12 и основного M40 worker pool30.11 наблюдался один slot:
не удерживать slot контроллера подготовки, когда production Native runner
должен самостоятельно зарезервировать тот же slot. Закрывать резервирование
подготовки на границе фаз; нативные лимиты и собственную reservation runner
сохранять. Совместные списки ресурсов, включая архивируемое дерево Python,
нормализовать через `coalesce_resource_requests`, сохраняя каждый writer.
Отказ до расчёта не требует нового Train.

В watchdog и фоновых аудиторах записывать тип исключения, repr, traceback
и конкретный нарушенный предел. Bare assert с пустым reason недостаточен
для диагностики прерывания. Перерыв независимого чтения не доказывает
повреждения исходных данных и не разрешает повторять завершённый расчёт.
Для повторного чтения закрытого восстановления сначала повторно проверить
полный набор файлов, размеры и SHA по неизменному архивному inventory.

Наличие буквы диска в старой инструкции не доказывает текущий mount.
30.11 локально X отсутствовал, Y соответствовал проверенному disk2tb;
для каждого сеанса повторно проверять фактическое подключение и marker.
''','utf8')
print(json.dumps(dict(checkpoint_bytes=(D/'GoalProgress-20261130-ClosedCadence-COn-Fourth.json').stat().st_size,report_bytes=(D/'ClassicNsGenFrozenCadence-20261130.ru.md').stat().st_size)))
