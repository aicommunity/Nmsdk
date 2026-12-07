import json,os,hashlib,datetime
from pathlib import Path
T=Path(os.environ['TEMP']);D=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner')
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
def load(p):return json.loads(p.read_bytes())
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
def rec(p):return dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
M=load(T/'tl-status-verified-17-20261204.json');J=load(T/'tl-status-verified-12-20261204.json');E=load(T/'tl-status-verified-11-20261204.json');F=load(T/'tl-fleet-status-current-20261204.json')
assert M['terminal.json']['execution']==J['terminal.json']['execution']==E['terminal.json']['execution']=='completed'
assert M['final-closure.json']['all_processes_closed'] and J['final-closure.json']['all_processes_closed']
def phase(v):return dict(counts=v['metrics']['pooled_counts'],model_revision=v['metrics']['model_revision'],target_spike_lags_from_last_input=v['target_spike_lags_from_last_input'],early_target_spike_count=v['early_target_spike_count'])
r=dict(kind='timelearner_matched_scientific_status_readback',schema_version=1,UTC=now,source_readbacks={host:dict(job=x['job'],verified_UTC=x['UTC'],readback_sha256=rec(T/('tl-status-verified-'+host+'-20261204.json'))['sha256']) for host,x in [('17',M),('12',J),('11',E)]},Classic_Ns_native_evaluation=dict(job=M['job'],execution='completed',all_processes_closed=True,source_training_full_history_available=False,threshold=M['terminal.json']['threshold'],threshold_really_confirmed=True,protocol='historical_same_matrix',independent_holdout=False,training_convergence_proved=False,phases={k:phase(v) for k,v in M['terminal.json']['phases'].items()},independent_archive_reader_complete=False),Branch_Ns_Train=dict(job=J['job'],execution='completed',all_processes_closed=True,roles=[dict(test_id=x['test_id'],model_revision=x['result']['physical_model_revision'],training_status=x['result']['training_status'],model_elapsed=x['result']['model_elapsed'],wall_elapsed=x['result']['wall_elapsed'],recognition_assessed=False) for x in J['terminal.json']['cases']],training_convergence_proved=False),Classic_Ns_legacy_independent_reader=dict(job=E['job'],execution='completed',observations=24,figure_sets=48,external_receipt=E['terminal.json']['receipt'],new_Native_calls=0,all_48_manually_reviewed=False),matched_Train_execution_count=8,matched_full_Train_observation_acceptances=6,matched_Classic_native_history_export_errors=2,remaining_matched_models_to_evaluate=6,whole_plan_complete=False)
save(D/'MatchedScientificStatusReadback-20261204.json',r)
w=load(T/'tl-actual-legacy-native-final-input-bindings-20261204.json')
save(D/'MatchedLegacyGrowthRoutingDefect-20261204.json',dict(kind='timelearner_concrete_legacy_growth_routing_defect',schema_version=1,UTC=now,status='confirmed_not_fixed',topology='Classic',normalization='synapse_count',witness=w,source=dict(repository='https://github.com/aicommunity/Nmsdk-PulseLib.git',commit='216167ea121ac82ae5d1a28f35633aa6f81d229f',path='Core/NNeuronTimeLearner.cpp',function='RelinkDendriteSynapsesToDataset',finding='Only proximal segment1 is detached; intermediate former tips remain generator-driven after growth.'),scientific_limits=['The recorded legacy classification describes its actual archived graph and must not be credited as correct nominal tip-only routing.','The single inspected native graph has4 of4 expected excitation targets; this is not universal proof for all modes.','Historical August visual observations remain observations of their original conditions; their actual graphs and defect introduction date have not been established.'],next_acceptance=['Reproduce multiple tip moves using actual learner and ordinary scheduler, not a copied function.','Remove obsolete learner-owned generator input bindings at legal structural boundaries while preserving actual physical parameters and unrelated links.','Verify affected Ns/Rs and inhibition routing with separate immutable corrected runtime.'],live_or_historical_models_modified=False))
p=D/'PlanStatus-20261204.json';d=load(p)
d.update(UTC=now,local_status_time='09:14 Europe/Moscow',fleet_verified_at=F['UTC'],all_six_hosts_reachable=all(x['access']=='ok' for x in F['workers']),active_plan_Native_Trains=0,active_plan_frozen_evaluations=0,active_plan_builds=0,polled_analysis_jobs_all_closed=True,latest_scientific_details_verified_at=now,latest_matched_progress_receipt='MatchedScientificStatusReadback-20261204.json',new_concrete_legacy_routing_defect='MatchedLegacyGrowthRoutingDefect-20261204.json')
x=d['remaining_in_order'][0];x.update(completed_cold_Trains=8,actual_live_Native_Trains=0,actual_live_frozen_evaluations=0,accepted_full_comparison_pairs=2,accepted_full_Train_observation_roles=6,recognition_assessed_for_models=2,current_pair=None,remaining_models_to_evaluate=6,truthful_legacy_final_model_handoff_pending=False,actual_training_references_comparison_pending=True,source_routing_defect_requires_targeted_fix=True)
d['remaining_in_order'].insert(0,dict(work='Fix concrete Classic legacy stale generator input links after growth; verify only affected routing',defect='MatchedLegacyGrowthRoutingDefect-20261204.json',general_A_L_audit_reopened=False))
save(p,d)
md='''# Проверенный статус TimeLearner: 04.12.2026, 09:14 МСК

План этапов0–12 не завершён. Начальный этап0 принят; исходные этапы1–12
сохраняют незакрытые части. Согласованные16 алгоритмических и lifecycle-
контрактов A1–A8/L1–L8 и дополнительная проверка H1 приняты. Это не процент
готовности плана. Новый конкретный дефект получает адресную проверку;
общий аудит автоматически не открывается заново.
[Счётчики и прежние доказательства](PlanStatus-20261204.json).

## Научные результаты

Завершён блок торможения:20 Train-процессов,20 отдельных Test фиксированных
моделей,160 полных Test-наблюдений. Девять моделей отвечают численному
критерию TP≥1/TN≥2; десять молчат при сохранённом пороге100 и имеют
NonSeparable; Branch/Rs/Off даёт1 TP/6 FP/1 TN. Исходы Train:5
BudgetExhausted и15 InvalidObservation, ни одного Exact.
[Все20 случаев](InhibitionFrozenRecognitionResults-20261203.json).

| Условие | TP / FP / FN / TN | Выход на цель от последнего входа |
|---|---|---|
| Classic/Ns/NextSeg | 1 / 1 / 0 / 6 | −230,5 мс: ранний выход |
| Classic/Rs/NextSeg | 1 / 2 / 0 / 5 | +9,5 мс |
| Classic/Rs/SegEI | 1 / 3 / 0 / 4 | +14,5 мс |
| Branch/Ns/Off | 1 / 3 / 0 / 4 | −227,5 мс: ранний выход |

Ранее принятый Classic/Rs/TauH0 с C=0,25 нФ дал1 TP/0 FP/0 FN/7 TN,
выход через2,5 мс после последнего входа.
[Источники и пределы](ScientificProfilePairsEvidenceCredit-20261203.json).
Все эти итоги — Historical Same-Matrix: порог подбирается на той же
матрице и проверяется настоящим прогоном. Это не независимое обобщение.
Ранний выход на цель отдельно отмечен и не доказывает распознавание всей
пачки. Численные результаты сохранённой модели не подтверждают сходимость Train.

## Последний ограниченный блок legacy/native

Все четыре пары Classic/Branch ×Ns/Rs, всего8 исполнений Train, завершились.
Полные наблюдения приняты для6 ролей. В двух ранних native-ролях Classic
сохранены настоящие конечные модели, DATA4 и трассы, но экспорт полной
истории завершился ошибкой. Утраченную историю не достраиваем; эти попытки
не повторялись ради публикации. Исправление экспорта принято двумя короткими
регрессиями. Native здесь означает явное принятие графа общим сервисом при
свойстве ControllerVersion=1; configured V2 не заявляется.
[Последний readback](MatchedScientificStatusReadback-20261204.json),
[исправление экспорта](MatchedNativeExportAcceptance-20261204.json).

Последняя пара Branch/Ns также завершена: legacy остановлен по1800 с времени
вычисления, native —по160 с модельного времени. Обе роли и журнал приняты;
подтверждения сходимости нет. Калибровка и Test этих двух моделей ещё не выполнены.

Для сохранённых Classic/Ns выполнены baseline, настоящее подтверждение
порога и отдельный Test —по8 полных проб на фазу:

| Контроллер Train | Test: TP / FP / FN / TN | Выход на цель от последнего входа |
|---|---|---|
| legacy | 1 / 5 / 0 / 2 | +12 мс |
| общий native-сервис | 1 / 4 / 0 / 3 | +13,5 мс |

Это диагностическая оценка фактических сохранённых моделей после остановки
по ограничениям. Остальные6 конечных моделей данного блока ещё требуют
оценки. Native-модель Classic/Ns не имеет принятой полной истории Train.

## Новый конкретный дефект Classic legacy

В сохранённой legacy-модели Classic/Ns обнаружены18 лишних возбуждающих
связей генератора с прежними кончиками дендритов: фактически37 целей вместо
ожидаемых19. В коде RelinkDendriteSynapsesToDataset отключается прежний
проксимальный сегмент1, а промежуточные бывшие кончики после роста остаются
подключёнными. В отдельно проверенной native-модели найдены4 из4 ожидаемых
связей; это не доказывает исправность всех режимов.
[Точный свидетель и условие исправления](MatchedLegacyGrowthRoutingDefect-20261204.json).

Поэтому приведённые1 TP/5 FP/2 TN характеризуют фактически сохранённую
legacy-схему и не подтверждают корректность заявленной схемы с входами
только на текущих кончиках. Дата появления дефекта и исторические графы
августа ещё не установлены; визуальные августовские4/8–6/8 не отменяются.
Исправление пока не выполнено. Следующий шаг —реальная минимальная
регрессия роста, исправление принадлежащих learner связей и проверка
затронутых режимов в отдельном runtime. Работающие и исторические модели
не изменяются. Общий аудит A/L заново не открывается.

## Данные, анализ и иллюстрации

Полный комплект Classic/Ns legacy/native и трёх фаз legacy-оценки сохранён
внешне:316 файлов,490357154 исходных байта,39717604 байта сжатого архива.
На Elder независимо восстановлены все316 файлов, заново оценены24 пробы,
построены48 наборов Soma/LT-графиков; результаты совпали. Четыре выбранных
изображения просмотрены; ручной просмотр всех48 не заявляется.
[Ссылка на внешний результат читателя](MatchedScientificStatusReadback-20261204.json).
Тяжёлые данные и изображения в Git не добавляются.

Ранее построены432 набора по216 наблюдениям baseline/подтверждения/Test;
это не216 независимых Test. Для выбранных изображений есть отдельная
визуальная приёмка. Приняты независимые чтения4 Train-архивов без торможения
и Classic/Rs NextSeg/Both. Новые проверки scorer на реальном корпусе —10/10
без skips, включая повреждение данных и модели.
[Scorer](MatchedPhysicalArchiveScorerCorpus10-20261204.json),
[архивы NextSeg/Both](ClassicRsNextSegBothTrainArchivesAccepted-20261204.json).
Публикация отдельного комплекта исходного физического допуска4/4 ранее
остановилась на резервировании; сам расчёт и исходные данные сохранены,
повторять его не требуется.

## Конечный остаток в принятом порядке

| Работа | Условие закрытия |
|---|---|
| Конкретный дефект legacy Classic | Минимальная регрессия роста, исправление устаревших входных связей, проверка затронутых Ns/Rs и торможения; явная граница исторического воспроизведения |
| Ограниченное сопоставление контроллеров | Зачесть8 исполнений и ошибки экспорта, сопоставить действительные references, оценить оставшиеся6 моделей, не выдавая остановку за сходимость |
| Полнота научной матрицы | Зачесть прежние профили, частоты, порядок/ITI и отрицательные исходы; выполнить только подтверждённые пробелы |
| Комплект результатов | Закрыть оставшиеся архивы и независимых читателей, выбранные рисунки и воспроизводимый пересчёт |
| Реестры и пакет экспериментов | Завершить runtime-покрытие217 публичных и9 унаследованных свойств, интегрировать400 записей миграции, проверить относящиеся callers, свести publisher/recovery доказательства |
| Отчёты и документация | Внести итоговые данные в Classic/Branch DOCX v7, проверить каждую страницу; v7 остаётся черновиком |
| Интеграция | --no-ff сначала в изменённых сабмодулях, затем в корне; проверить origin, gitlinks и ветки исполнителей |

В09:13 МСК проверены все шесть машин: связь доступна; распознанных Native-
заданий и сборок плана нет. Прежние задания завершены, не потеряны и не
перезапускаются. На Elder около1,7 ГиБ локального места, на Data4 M40 около9,1;
на .12 около62,5 ГиБ, выше обязательных32. Большие данные направляются на
disk2tb; места Elder недостаточно для нового обычного Train без подготовки
выходного тома. Пользовательское основное дерево не меняется.

Научные результаты уже есть, окончательный комплект ещё не выпущен.
Остаток включает конкретное исправление алгоритмической реализации и
оценку моделей, а также документы и интеграцию. Это ещё не только оформление.
Процент и точная дата завершения не установлены.8/8 и Exact у каждого
Train не являются условиями завершения рефакторинга.
'''
(D/'PlanStatus-20261204.ru.md').write_text(md,'utf8')
print(json.dumps(dict(updated=[str(D/name) for name in ['PlanStatus-20261204.ru.md','PlanStatus-20261204.json','MatchedScientificStatusReadback-20261204.json','MatchedLegacyGrowthRoutingDefect-20261204.json']],executed_comparison_Trains=8,full_observation_roles=6,live_native_processes=sum(x['native_processes'] for x in F['workers'])),ensure_ascii=False))
