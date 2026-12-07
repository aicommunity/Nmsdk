from pathlib import Path
import os,json,datetime
D=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner');T=Path(os.environ['TEMP']).resolve()
p=D/'AcceptedCompletionOrderProgress-20261202.ru.md';s=p.read_text('utf8');s+='''

При просмотре восьми выбранных целевых рисунков четырёх Gen-моделей
обнаружено обрезание вертикальной подписи LT у Classic/Rs. Данные,
пороги и времена событий не менялись. Исправлен только экспорт холста
(tight bounding box); исправленный LT-график заново построен на M40
и просмотрен, подпись и деления читаются. Прежние кэши сохранены.
Новая графическая версия имеет те же12 условий и384 набора;
две модели заново отрисованы, следующая считается. Общий data-аудит
из-за оформления не повторяется.

На .8 подтверждение порога Fast3 Classic/Rs при2000Гц дало1 TP/1 FP/
0 FN/6 TN; один целевой спайк —через3мс после последнего входа.
Отдельный Test ещё идёт. Branch той же пары закончил Test с1 TP/6 FP/
0 FN/1 TN на исходной структуре. Старые Train не повторялись.
На .12 подтверждены471 первичная проба большого R6 Train,
на .4 —15 завершённых условий из16. Это текущий ход, не конечные исходы.
''';p.write_text(s,'utf8')
p=D/'Core12IndependentReader-20261203.ru.md';s=p.read_text('utf8');s+='''

Графическая приёмка обнаружила частный дефект экспорта: длинная подпись
LT у Classic/Rs обрезалась при фиксированной границе холста. Исправление
учитывает полный bounding box художников Matplotlib и небольшое поле;
наблюдения, масштаб данных и пороги сохранены. Новый график проблемного
случая построен и просмотрен. Предыдущая публикация остаётся версией1,
актуальная версия2 выполняется по той же конечной декларации12 моделей.
Численный пересчёт192 предъявлений повторять для этого не требуется.
''';p.write_text(s,'utf8')
p=D/'RetainedFast3TwoRecognitionDeclared-20261203.json';f=json.loads(p.read_bytes());f['last_readback']=json.loads((T/'tl-accepted-completion-current-8-20261203.json').read_bytes());p.write_text(json.dumps(f,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
p=D/'FiniteAlgorithmLifecycleRemainder-20261203.json';f=json.loads(p.read_bytes());f['remaining'][0]['latest_readback']=json.loads((T/'tl-accepted-completion-current-12-20261203.json').read_bytes());f['UTC']=datetime.datetime.now(datetime.timezone.utc).isoformat();p.write_text(json.dumps(f,ensure_ascii=False,indent=2)+'\n','utf8')
p=D/'AcceptedCompletionOrderProgress-20261202.json';f=json.loads(p.read_bytes());f['UTC']=datetime.datetime.now(datetime.timezone.utc).isoformat();f['scientific_jobs']['Jump12'].update(raw_trials=471,last_observation='2026-12-03T00:42:47Z');f['scientific_jobs']['Worker4'].update(completed_cases=15);f['scientific_jobs']['Win8'].update(last_observation='2026-12-03T00:42:47Z',phase='Test',Classic_confirmation_counts={'TP':1,'FP':1,'FN':0,'TN':6},Classic_confirmation_target_from_last_ms=3,Branch_Test_counts={'TP':1,'FP':6,'FN':0,'TN':1},separate_Test_complete=False);p.write_text(json.dumps(f,ensure_ascii=False,indent=2)+'\n','utf8')
p=D/'AlgorithmDescriptions/revision7/authoring-status-20261202.json';f=json.loads(p.read_bytes());f['new_Fast3_Classic_confirmation_input']={'source':'../../RetainedFast3TwoRecognitionDeclared-20261203.json','counts':{'TP':1,'FP':1,'FN':0,'TN':6},'target_after_last_input_ms':3,'separate_Test_complete':False,'DOCX_content_integrated':False};p.write_text(json.dumps(f,ensure_ascii=False,indent=2)+'\n','utf8')
print('Updated exact current checkpoints; whole plan remains active.')
