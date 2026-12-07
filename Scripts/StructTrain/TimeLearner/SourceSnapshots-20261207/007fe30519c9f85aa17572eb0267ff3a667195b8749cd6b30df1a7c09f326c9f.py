from pathlib import Path
import os,json,datetime
B=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner');T=Path(os.environ['TEMP'])
def read(name):
 r=json.loads((T/name).read_bytes());return json.loads(r['stdout'])if isinstance(r,dict)and 'stdout'in r else r
p=B/'GoalProgress-20261130-RsCausal-Traversal.json';v=json.loads(p.read_bytes());v['UTC']=datetime.datetime.now(datetime.timezone.utc).isoformat();latest=read('tl-cycle-M40-Rs-rotation2-and-shared-cache-latest-20261130.json');v['shared_published_report_cache'].update(ready=True,verified_result=latest['M40-published-temporal-report-cache-20261130-r2'],UNC_index='//10.245.1.15/E/Nmsdk-StructTrainExpData/cache/timelearner/PublishedTemporalReports-20261130/index.html');v['short_continuous_remaining_rotations']['baseline_rotation2_result']=latest['rs-baseline-short-continuous-rotation2-m40-20261130'];v['short_continuous_remaining_rotations']['baseline_rotation0_2_full_primary_dispatch']=read('tl-cycle-ClassicRs-baseline-short-rotations0-2-full-primary-20261130-dispatch-20261130.json');v['pending'][3]='Both published galleries now have verified readable shared caches on Data2: 5912 restored members,2309 local HTML links,892340736 allocated bytes within1GiB. Complete remaining manual visual QA and actual scientific coverage; caches do not replace the canonical archive.';v['fleet_after_latest_completed_results']=json.loads((T/'timelearner-fleet-final-science-resume-20261130.json').read_bytes());v['current_jobs']['M40_baseline_short_continuous'].update(rotation2_completed=True,rotation2_counts=dict(TP=1,FP=1,FN=0,TN=6),rotation2_target_spikes_before_and_after_fourth=True);assert v['accepted_stages']==[0]and not v['goal_complete'];p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+chr(10),'utf8')
p=B/'CurrentStatus-20261130.ru.md';s=p.read_text('utf8').replace('''их отдельное чтение из архива прошло, просмотрены 12 выбранных изображений.
Полный визуальный просмотр ещё открыт. На M40 и Elder начаты следующие
проверки с целью предпоследней; полный набор позиций ещё не пройден.''','''их отдельное чтение из архива прошло, просмотрены 12 выбранных изображений.
Полный визуальный просмотр ещё открыт. Цель предпоследней на M40 дала
1 TP/1 FP/6 TN, но два целевых спайка: за 236,5 мс до четвёртого входа
и через 3,5 мс после него. Та же позиция на Elder ещё рассчитывается;
полный набор позиций не пройден.''',1).replace('''все 283 набора рисунков сомы/LT и 1985 локальных ссылок. Общий кэш
двух опубликованных галерей подготовлен в очереди disk2tb; он ожидает
освобождения вычислительных ресурсов M40 и пока не объявлен готовым.
Полная визуальная приёмка всех рисунков ещё открыта.''','''все 283 набора рисунков сомы/LT и 1985 локальных ссылок.
Обе галереи уже доступны в проверенном общем кэше disk2tb:
`//10.245.1.15/E/Nmsdk-StructTrainExpData/cache/timelearner/PublishedTemporalReports-20261130/index.html`.
Восстановлены 5912 файлов; проверены 2309 локальных ссылок.
Положительные части и детали LT доступны с общей страницы;
полная визуальная приёмка всех рисунков ещё открыта.''',1);p.write_text(s,'utf8')
p=B/'ClassicRsShortContinuousTargetLast-20261130.ru.md';s=p.read_text('utf8');s+='''

Общая читаемая галерея опубликованных рисунков находится в кэше disk2tb:
`//10.245.1.15/E/Nmsdk-StructTrainExpData/cache/timelearner/PublishedTemporalReports-20261130/index.html`.
Она объединяет 32 реакции этой проверки и 283 реакции отдельной серии
с настройкой числа синапсов; результаты этих семейств не объединяются
в одну оценку точности. Первичные архивы сохранены на M40.

В следующем порядке на M40 цель предъявлена предпоследней. Получены
1 TP/1 FP/6 TN; фактические целевые импульсы в 4,153; 4,233; 4,393; 4,633 с,
спайки в 4,3965 и 4,6365 с. Таким образом, досрочный дополнительный
спайк возник и на этой позиции. Это ещё одна проверенная зависимость
от предыстории; все остальные позиции цели ею не заменяются.
''';p.write_text(s,'utf8')
print('Recorded ready shared cache and the completed third baseline target position.')
