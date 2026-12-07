from pathlib import Path
import os,json,datetime
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner';T=Path(os.environ['TEMP'])
def read(name):
 r=json.loads((T/(name+'.json')).read_bytes());assert r['rc']==0;return json.loads(r['stdout'])
p=D/'GoalProgress-20261130-ClosedCadence-COn-Fourth.json';c=json.loads(p.read_bytes());c['UTC']=datetime.datetime.now(datetime.timezone.utc).isoformat();f14=read('tl-cycle-Win14-fourth-all14-scientific-results-20261130');f8=read('tl-cycle-Win8-fourth-all14-scientific-results-20261130');c['fourth_history']['14'].update(common_history_analysis='completed; all14 preserved',catalogue=f14['terminal']['catalogue'],rows=f14['cases'],independent_reader_pending=True);c['fourth_history']['8'].update(probe_rows=f8['cases'],all14_changed_probes_FP=True,all14_final_positive_controls_TP=True);c['frozen_33_condition_matrices']['14']['independent_reader']=dict(execution='completed',catalogue=dict(relative='experiments/2026-11-30/Win14-NsGen-cap32-33conditions-independent-reader4-20261130-r2.json',sha256='c481616a5edbde9ab64af1f48ce64087065e5c89db3ad82cf92a4b83c3098501',size=1390),observations=283,conditions=33,paired_first_trials=16,full_control_Git_bundles_verified=36,archive_members_verified=7495,prior_failed_reader_and_source_primary_preserved=True)
for ip,sha,size in [('12','b52fa8bff333555c4fe777724ce4e54e2a6ccdb117b25f4ae59d8031668b7f45',3318),('17','c6b97a7fceef62f5518002a7343d87bf5e1e6864675974015ff96f7d1b9d0d47',3493)]:
 c['C_On'][ip]['complete_original_Train_and_actual_Test_primary']=dict(relative='experiments/2026-11-30/COn-Train-actual-Test-complete-primary-'+ip+'-20261130-r2.json',sha256=sha,size=size,SDK_and_runtime_bytes_included=True,independent_restore_pending=True)
 c['C_On'][ip]['figures']=dict(job='COn-frozen-Test-Soma-LT-gallery-'+ip+'-20261130'+('-r2'if ip=='17'else''),execution='dispatched; awaiting terminal readback',new_native_calls=0)
c['frozen_33_condition_matrices']['8']['figure_job']=dict(id='classic-nsgen-all33-Soma-LT-gallery-win8-20261130',intended_observations=283,execution='dispatched; awaiting terminal readback',source_primary_not_changed=True)
c['pending']=[x for x in c['pending']if not x.startswith('Independent final read of Win14')and not x.startswith('Complete primary archive publication of C-On')];c['pending'].append('Independent restore of both now published C-On complete primary bundles; figure generation and visual review.');c['pending'].append('Actual per-context search allocation analysis before any broader statement about C-trim; explore explicit candidate-budget control without changing captured references or tolerances.');c['fleet']=json.loads((T/'tl-fleet-closed-cadence-COn-latest-20261130.json').read_bytes());p.write_text(json.dumps(c,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
p=D/'ClassicNsGenFrozenCadence-20261130.ru.md';s=p.read_text('utf8');s=s.replace('Подробная оценка\nкаждой изменённой пробы и независимое повторное чтение архива ещё открыты.','При штатном пересчёте полных окон все14 изменённых проб дали FP,\nа каждый из14 завершающих исходных target — TP. Независимое повторное\nчтение архива ещё открыто.');s=s.replace('Такие же14 нативных условий модели с лимитом32 завершены; анализ общей\nистории и первичный архив готовятся отдельно. Результаты базовой модели\nне переносятся на эту модель по сходству названия алгоритма.','''Такие же14 условий модели с лимитом32 завершены и архивированы.
Во всех14 случаях сохранность общей истории и причинного префикса проверена.
Исходный target в конце каждого условия распознан. Ответ именно изменённой
пробы, а не суммарный счётчик восьмёрки, приведён в таблице.

| Четвёртый импульс от первого, мс | Базовая: Reset | Базовая: непрерывно | Лимит32: Reset | Лимит32: непрерывно |
|---|---|---|---|---|
| 280 | FP | FP | FP | FP |
| 320 | FP | FP | TN | FP |
| 360 | FP | FP | TN | FP |
| 400 | FP | FP | TN | FP |
| 440 | FP | FP | FP | FP |
| 520 | FP | FP | FP | FP |
| 560 | FP | FP | TN | FP |

Таким образом, модель с лимитом32 различает четыре из семи изменений
четвёртого импульса при сбросе. После той же предыстории в непрерывном
потоке различение этих примеров теряется. У базовой модели все семь
изменений вызывают ложный ответ в обоих режимах. Равенство записанного
префикса не является проверкой равенства скрытого состояния после изменения
четвёртого входа. Для всех28 новых условий положительный контроль прошёл;
серия не подменяется моделью, которая молчит на любых паттернах.''');s=s.replace('reader .4 выполняется отдельной попыткой после прерывания watchdog.\nПрерывание анализа не потребовало нового нативного расчёта.','''reader .4 завершил отдельную попытку после прерывания watchdog:
все33 условия/283 наблюдения,16 пар первых откликов и36 bundles с точными
байтами tracked-файлов проверены. Все7495 исходных членов архива восстановлены.
Прерывание анализа не потребовало нового нативного расчёта.''');s=s.replace('- `ClassicNsGen-fourth-history-14-native-conditions-Win8-primary-20261130.json`.','- `ClassicNsGen-fourth-history-14-native-conditions-Win8-primary-20261130.json`;\n- `ClassicNsGen-cap32-fourth-history-14-native-conditions-Win14-primary-20261130.json`.');p.write_text(s,'utf8')
p=D/'CurrentStatus-20261130.ru.md';s=p.read_text('utf8');s=s.replace('для базовой модели все14 сравнений общей истории и причинного префикса\nпрошли. Независимые чтения, новые галереи и оставшиеся режимы открыты.','''для обеих моделей все14 сравнений общей истории и причинного префикса
прошли. Базовая отвечает на все изменённые пробы. Модель с лимитом32
отвергает четыре из семи при Reset; без сброса все семь становятся FP.
Исходные положительные контроли проходят во всех28 случаях. Все33 условия
cap32 и36 управляющих Git bundles независимо проверены на .4.
Независимые чтения архивов C-On и четвёртого импульса, новые галереи
и оставшиеся режимы открыты.''');p.write_text(s,'utf8')
p=D/'README.md';s=p.read_text('utf8');p.write_text('''Срез30.11.2026: [актуальное состояние](CurrentStatus-20261130.ru.md),
[Classic/Ns: порядок, интервалы и роль четвёртого импульса](ClassicNsGenFrozenCadence-20261130.ru.md),
[проверяемые источники](GoalProgress-20261130-ClosedCadence-COn-Fourth.json).
Две серии по33 условия и28 дополнительных проб четвёртого импульса завершены.
C-On прошёл реальный перенос и Test с1 TP/6 FP/1 TN, без Exact.
Галереи новых серий и оставшиеся приёмки этапов1–12 ещё открыты.

'''+s,'utf8')
print('Updated checkpoint and four documentation entries; no binary data.')
