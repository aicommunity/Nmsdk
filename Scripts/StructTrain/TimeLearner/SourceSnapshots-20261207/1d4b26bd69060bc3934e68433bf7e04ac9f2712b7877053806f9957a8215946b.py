from pathlib import Path
import os,json,datetime,subprocess
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');B=R/'Docs/StructTrain/TimeLearner';T=Path(os.environ['TEMP'])
def read(name):
 raw=json.loads((T/name).read_bytes());return json.loads(raw['stdout'])if isinstance(raw,dict)and 'stdout'in raw else raw
p=B/'GoalProgress-20261130-RsCausal-Traversal.json';v=json.loads(p.read_bytes());v['UTC']=datetime.datetime.now(datetime.timezone.utc).isoformat();v['source_root_commit_before_this_update']=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
v['round_robin_quantum_followup']['independent_full_audit']=read('tl-cycle-Win14-Rs-cold-full-audit4-r2-current-20261130.json');v['round_robin_quantum_followup']['full_primary_audit_passed']=True
v['short_matched_reset_verification']=dict(primary_reader=read('tl-cycle-ClassicRs-short-matched-reset-pairs-independent-reader4-20261130-latest-state-20261130.json'),temporal_report=read('tl-cycle-ClassicRs-short-matched-reset-pairs-Soma-LT-report4-20261130-latest-state-20261130.json'),temporal_report_archive_reader=read('tl-cycle-Rs-short-32-report-archive-reader-final-20261130.json'),manual_visual_QA=dict(images=json.loads((T/'Rs-short-pair-selected-LT-QA-20261130/manifest.json').read_bytes())['images'],images_viewed=12,selected_target_observations=4,full_recovery_LT_overviews=4,positive_LT_overviews=4,positive_Soma_full_windows=4,full_visual_acceptance_complete=False,observed='Both models show the extra early target event only with preserved dynamics. Positive-detail scales expose the threshold region while ordinary views retain deep negative recovery.',viewer_limitation='The landing page shows full-recovery LT overviews. The separately generated positive-lobe and peak-detail LT views are in each trial folder; not all are linked from the landing page.'))
v['short_continuous_target_first']['candidate_final']=read('tl-cycle-Elder-Rs-target-first-actual-result-and-waiter-rejection-20261130.json');v['short_continuous_target_first']['baseline_rotation_analysis']=read('tl-cycle-Rs-baseline-two-rotation-analysis-readback17-20261130.json');v['short_continuous_target_first']['both_models_completed']=True
v['short_continuous_remaining_rotations']=dict(baseline_rotation2_dispatch=read('tl-cycle-rs-baseline-short-continuous-rotation2-m40-20261130-dispatch-20261130.json'),baseline_rotation2_last_state=read('tl-cycle-rs-baseline-short-continuous-rotation2-m40-20261130-fresh-check-20261130.json'),candidate_rotation2_first_attempt=read('tl-cycle-Elder-Rs-target-first-actual-result-and-waiter-rejection-20261130.json')['old_waiter_journal'],candidate_rotation2_first_attempt_no_Native_execution=True,candidate_rotation2_r2_dispatch=read('tl-cycle-rs-candidate-short-continuous-rotation2-elder11-20261130-r2-dispatch-20261130.json'),candidate_rotation2_r2_state=read('tl-cycle-rs-candidate-short-continuous-rotation2-elder11-20261130-r2-corrected-fresh-check-20261130.json'),remaining_positions_not_completed=True)
v['verified_short_pair_duplicate_retirement']=dict(baseline=read('tl-cycle-M40-retire-short-pair-fresh-result-20261130.json'),candidate_rejected_before_removal=read('tl-cycle-Elder-retire-verified-Rs-short-pair-working-copies-20261130-bounded-diagnosis-20261130.json'),candidate_completed_r2=read('tl-cycle-Elder-retire-verified-Rs-short-pair-working-copies-20261130-r2-corrected-fresh-check-20261130.json'),unique_primary_preserved=True,all_four_working_copies_verified_against_independently_restored_archive_before_removal=True)
v['corrected_all33_report_new_archive_reader']=read('tl-cycle-Win8-all33-fixed-temporal-report-independent-reader4-20261130-dispatch-20261130.json');v['current_jobs']['Win14_matched_Rs_traversal']=dict(round_robin_closed=True,round_robin_reason='maximum_sweeps_exhausted',round_robin_full_primary_audit_passed=True,sequential_native_Train_running=True,quantum4_queued=True)
v['current_jobs']['Elder_candidate_short_continuous']=dict(target_last_completed=True,target_first_completed=True,rotation2_r2_native_started='2026-11-30T19:12:35.261047+00:00')
v['current_jobs']['M40_baseline_short_continuous']=dict(target_last_completed=True,target_first_completed=True,rotation2_native_started='2026-11-30T19:08:41.865983+00:00')
v['current_jobs']['Elder_closed_short_pair_primary_archive']=dict(completed=True,independent_full_restore_passed=True);v['current_jobs']['Worker4_32_short_temporal_report']=dict(completed=True,archive_readback_passed=True,selected_images_viewed=12,full_visual_QA_pending=True);v['current_jobs']['Worker4_all33_temporal_report_reader']=dict(original_failed_revision_preserved=True,corrected_revision_archive_readback_started=True,new_Native_calls=0)
v['pending']=['Collect both rotation2 frozen results and complete the remaining declared target positions/ITI, preserving full windows, timings and valid negative outcomes. Target first starts after reset; it is not the same preceding-state experiment as target last.','Collect sequential and quantum4 Classic/Rs cold results on .14, and C-On/C-Off cold pairs on .8 and .12. Audit every new Train and perform real model transfer, threshold confirmation and frozen recognition; do not promote stopped results to Exact.','Complete full visual QA of all32 short reset/stream observations; publish a convenient shared cache and link the existing positive LT detail views from a future viewer revision without changing image/data bytes.','Finish the separate corrected283-trial report archive readback and prepare its declared shared cache. Preserve earlier failed reader and source-link evidence.','Keep shared-volume capacity and owners explicit before the broader new Rs matrix; never invent a bypass ledger or update live SDK/runtime.','Retain all original stage1–12 requirements, mode coverage and DOCX-v6 work; only stage0 is formally accepted.']
assert v['accepted_stages']==[0]and not v['goal_complete'];p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+chr(10),'utf8')
p=B/'RsSearchBudgetAndColdFollowup-20261130.ru.md';s=p.read_text('utf8').replace('''В нём сохранены 7650 файлов, исходники SDK, фактически загруженные
библиотеки и Git-объявление опыта. Полный независимый аудит выполняется
на .4; первоначальный отказ чтения Windows-пути на Linux сохранён,
исправлено только извлечение имени файла в новом запуске аудитора.''','''В нём сохранены 7650 файлов, исходники SDK, фактически загруженные
библиотеки и Git-объявление опыта. Полный независимый аудит на .4 завершён
в 19:01:25 UTC: проверены все файлы, построение исходного состояния и
первичные измерения обучения. Его проверенный каталог:
`Win14-ClassicRs-roundrobin-cold-independent-full-audit4-20261130-r2.json`,
SHA256 `445ff0367ff827a945c1e7c65e1446033bed1c22165be6cdd0824c17dadc2e8e`.
Первоначальный отказ чтения Windows-пути на Linux сохранён;
исправлено только извлечение имени файла в новом запуске аудитора.''',1);p.write_text(s,'utf8')
p=B/'ClassicRsShortContinuousTargetLast-20261130.ru.md';s=p.read_text('utf8');s=s.replace('''Независимое восстановление и временные графики этих пар ещё открыты.''','''Независимое восстановление обеих пар завершено: проверены 13 063 файла,
все 32 реакции и шесть Git-комплектов объявлений. Повторный анализ
подтвердил исчезновение раннего спайка после сброса у обеих моделей.
Графики всех 32 реакций участков сомы и LT построены с фактическими входами;
их отдельное чтение из опубликованного архива проверило 634 файла,
совпадение наборов проб и 226 локальных HTML-ссылок.
Выборочно просмотрены 12 изображений четырёх целевых реакций:
полные LT-окна, их положительные части и потенциалы участков сомы.
Полный визуальный просмотр остальных реакций пока не выполнен.

Каталог рисунков: `ClassicRs-short-matched-reset-pairs-Soma-LT-report4-20261130.json`,
SHA256 `041f4103d0829ed78da54332f575de70858304715a6416d6113d1efb1c9594dd`.
Повторный анализ первичных данных:
`ClassicRs-short-matched-reset-pairs-independent-reader4-20261130.json`,
SHA256 `57468a26b49247d386ecdf2a039b30e07b6b90f233ed09da9f7ba0c1dbca8a11`.
Отдельное чтение рисунков:
`ClassicRs-short-matched-reset-Soma-LT-report-archive-reader4-20261130.json`,
SHA256 `11e715e6a9a92ef006bf075c4d752c575dcb8d1d6b713a3880d7f6ae8aca294f`.
Все каталоги находятся во внешнем архиве, в `experiments/2026-11-30`.

На рисунках участков сомы при сохранении динамики видны дополнительные
ранние волны в первом и втором участках; после сброса они отсутствуют.
В положительной части записанного сигнала LT видно превышение порога
около третьего импульса только в непрерывном варианте. Это согласуется
с влиянием оставшейся активности на ранний выход. Отдельное вмешательство
в каждый участок для доказательства его необходимого вклада не выполнялось.
Полные окна также сохраняют отрицательную фазу после выходного события;
её нельзя удалять из данных ради удобного масштаба положительных волн.''',1);s=s.replace('''Конечное двухсекундное окно также следует за другим паттерном.
Контролируемое сравнение сброса дано выше при неизменном порядке.''','''Конечное двухсекундное окно также следует за другим паттерном.
На Elder тот же порядок завершён для candidate: 1 TP/1 FP/6 TN,
единственный целевой спайк в 0,493 с, через 3 мс после четвёртого входа.
Оба результата относятся к фиксированным моделям и исходному набору;
полная проверка всех позиций цели ещё не завершена. На M40 и Elder
начаты следующие проверки с целью предпоследней.
Контролируемое сравнение сброса дано выше при неизменном порядке.''',1);p.write_text(s,'utf8')
p=B/'CurrentStatus-20261130.ru.md';s=p.read_text('utf8').replace('''В этом порядке цель предъявляется после начального сброса. На Elder
тот же порядок проверяется для второго сохранённого состояния.
Обе завершённые пары «непрерывный поток / сброс» уже помещены во внешний
архив; независимое восстановление и полные временные графики ещё нужны.''','''В этом порядке цель предъявляется после начального сброса. На Elder
получен тот же результат для второго состояния: 1 TP/1 FP/6 TN,
один целевой спайк через 3 мс после последнего импульса.
Обе пары «непрерывный поток / сброс» независимо восстановлены и повторно
проверены по всем 32 реакциям. Построены все 32 графика сомы и LT;
их отдельное чтение из архива прошло, просмотрены 12 выбранных изображений.
Полный визуальный просмотр ещё открыт. На M40 и Elder начаты следующие
проверки с целью предпоследней; полный набор позиций ещё не пройден.''',1).replace('''пары и независимого полного аудита. Выявлено взаимодействие частого''','''пары; независимый полный аудит первого случая уже пройден.
Выявлено взаимодействие частого''',1);p.write_text(s,'utf8')
p=B/'ImplementationStatus.ru.md';s=p.read_text('utf8').replace('''обходов и C-On/C-Off выполняются на .14 и .8.''','''обходов и C-On/C-Off выполняются на .14, .8 и .12.''',1).replace('''В ближайшем блоке из 12 условий завершены 9 обучений, 8 полных аудитов
и 7 проверок распознавания; следующие расчёты и аудит выполняются.''','''В указанном блоке из 12 условий завершены 12 обучений, 12 полных аудитов
и подтверждения порога с отдельным Test всех 12 фактически перенесённых
моделей. Это диагностические результаты остановленных состояний;
выполнение всех допусков обучения ими не доказано. Новые сравнения
обхода и C-On/C-Off учитываются отдельно от этих 12 условий.''',1);p.write_text(s,'utf8')
p=B/'ExperimentReadiness.ru.md';s=p.read_text('utf8').replace('''> Завершены 9 из 12 обучений ближайшего блока; готовые условия выполняются
> параллельно проверкам их данных.''','''> Завершены все 12 обучений указанного блока, их полные аудиты, подтверждение
> порога и отдельный Test фактически перенесённых моделей. Это диагностические
> результаты остановленных состояний. Новые сравнения обходов и C-On/C-Off
> выполняются отдельно, параллельно проверкам их данных.''',1);p.write_text(s,'utf8')
print(json.dumps(dict(updated_documents=7,accepted_stages=v['accepted_stages'],primary_observations_reaudited=32,temporal_Soma_LT_observations=32,selected_images_viewed=12,full_visual_acceptance=False,goal_complete=False)))
