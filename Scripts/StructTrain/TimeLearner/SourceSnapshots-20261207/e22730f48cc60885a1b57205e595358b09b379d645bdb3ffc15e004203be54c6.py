from pathlib import Path
import json,os,datetime
D=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner');T=Path(os.environ['TEMP']).resolve()
p=D/'Core12RecognitionPrimary-20261203.json';d=json.loads(p.read_bytes());r=json.loads((T/'tl-core12-primary-archive-current-20261203.json').read_bytes());v=json.loads((T/'tl-core12-primary-M40-published-closure-20261203.json').read_bytes());assert r['terminal']['execution']=='completed' and r['owner_identity_live']is False
assert r['declaration_tests']['testsRun']==9 and not any(r['declaration_tests'][k]for k in ('skipped','errors','failures'))
d.update(state='archive_published_and_M40_verified',actual_readback=r,published_objects_rechecked_on_M40=v['objects_verified'],archive_members=v['member_count'],expanded_bytes=v['expanded_bytes'],named_catalogue_equal=True,previous_attempt='Core12RecognitionPrimary-20261203-a1.json',independent_reader_complete=False,figures_complete=False,source_files_deleted=False)
p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
p=D/'Core12RecognitionPrimary-20261203.ru.md';s=p.read_text('utf8');s+='''

Приёмка03.12 в03:00 МСК: r2 завершена;9/9 проверок без ошибок и
пропусков, собственная идентичность процесса закрыта, Fast3-продолжение
по-прежнему живо. Сохранены3380 членов архива:3376 исходных файлов
и четыре файла декларации/реализации сбора. Полный размер2696796081Б,
сжатый144185512Б. Каталог88510Б опубликован по пути
`experiments/2026-12-03/Win8-Core12-recognition-full-primary-20261203.json`.
M40 независимо прочитал все три опубликованных объекта по полным SHA
и подтвердил побайтовое равенство именованного каталога. Тяжёлые первичные
объекты находятся на disk2tb, каталог —в авторитетном архиве M40.
Ветка Git содержит только код, документы и ссылки.

Архивная часть закрыта. Независимое восстановление и численный пересчёт
24 фаз/192 предъявлений, а затем временные рисунки остаются следующими
конкретными действиями. Это архив распознавания; он не подменяет отдельную
проверку полноты исходных Train-архивов всех12 условий.
''';p.write_text(s,'utf8')
p=D/'AcceptedCompletionOrderProgress-20261202.json';d=json.loads(p.read_bytes());d['UTC']=datetime.datetime.now(datetime.timezone.utc).isoformat();d['completed_now'].append('core12 recognition primary published:3380 files/2696796081 expanded bytes; M40 verifies catalogue and both overflow objects; no new model calculation');d['references'].append('Core12RecognitionPrimary-20261203.json');d['scientific_jobs']['Jump12'].update(raw_trials=442,last_observation='2026-12-02T23:58:51Z');d['scientific_jobs']['Worker4'].update(completed_cases=14,last_observation='2026-12-02T23:58:53Z');p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
p=D/'AcceptedCompletionOrderProgress-20261202.ru.md';s=p.read_text('utf8');s+='''

Следующий проверенный шаг03.12: опубликован полный комплект распознавания
12 Gen/PSI-условий,3380 файлов. M40 прочитал все опубликованные объекты
по SHA. Семь первоначальных и девять последующих проверок декларации
прошли; исходный отказ фонового чтения PID сохранён. Другой token не
подменяется недоказанным закрытием группы. Независимый пересчёт24 фаз
и подготовка рисунков ещё не завершены.
[Декларация, исходный отказ и принятый архив](Core12RecognitionPrimary-20261203.ru.md).
Последний опрос научных заданий: .12 —442 пробы, .4 —14 из16 условий;
оба процесса и Classic Fast3-подтверждение на .8 живы.
''';p.write_text(s,'utf8')
p=D/'ScientificEvidenceCredit-20261203.json';d=json.loads(p.read_bytes());d['recognition_full_primary_archive']='Core12RecognitionPrimary-20261203.json';d['recognition_archive_published']=True;d['recognition_archive_independent_numerical_reader_complete']=False;p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
p=D/'ScientificEvidenceCredit-20261203.ru.md';s=p.read_text('utf8').replace('Для всех12 условий ещё требуется свести полноту внешних архивов и приёмку\nрисунков там, где они не подтверждены позднейшими результатами.','Для всех12 условий опубликован [полный архив распознавания](Core12RecognitionPrimary-20261203.ru.md):\n3380 файлов; все опубликованные объекты проверены на M40 по SHA.\nНезависимый численный пересчёт этого комплекта и приёмка рисунков ещё\nтребуются. Полнота Train-архивов проверяется отдельно.')
p.write_text(s,'utf8')
for name in ['FiniteAlgorithmLifecycleRemainder-20261203.json','AcceptedCompletionOrderProgress-20261202.json']:
 p=D/name;d=json.loads(p.read_bytes())
 if name.startswith('Finite'):d['remaining'][0]['latest_readback']=json.loads((T/'tl-accepted-completion-current-12-20261203.json').read_bytes());d['UTC']=datetime.datetime.now(datetime.timezone.utc).isoformat()
 p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
print(json.dumps({'archive_members':3380,'archive_and_named_catalogue_verified':True,'independent_numerical_reader_complete':False,'new_Native_calls':0,'whole_plan_complete':False}))
