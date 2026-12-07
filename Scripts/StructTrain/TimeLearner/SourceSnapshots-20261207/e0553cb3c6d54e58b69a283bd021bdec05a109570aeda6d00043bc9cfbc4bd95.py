from pathlib import Path
import os,json,hashlib,datetime
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner'
prod=json.loads((T/'tl-Base12-Rs3-original-archive-r2-latest-20261205.json').read_bytes());reader=json.loads((T/'tl-Base12-Rs3-independent-r1-latest-20261205.json').read_bytes())
assert prod['files']['terminal.json']['execution']=='completed'and'MainPID=0\n'in prod['unit'];assert reader['files']['terminal.json']['execution']=='completed'and'MainPID=0\n'in reader['unit']
cat=prod['files']['catalogue.json'];report=reader['files']['report.json'];q=json.loads((T/'tl-control-M40-Base12-Rs3-original-Train-primary-20261205-r2/request.json').read_bytes());rd=json.loads((T/'tl-Worker4-Base12-Rs3-independent-full-Train-20261205-r1-dispatch.json').read_bytes());now=datetime.datetime.now(datetime.timezone.utc).isoformat()
assert cat['members']==3058 and cat['original_source_files']==report['original_source_files_verified']==3048 and report['all_84_loaded_byte_bindings_verified']
core={c['case_id']:c for c in json.loads((D/'Core12IndependentReader-20261203.json').read_bytes())['frozen_Test_summary']};cases=[]
for c in report['cases']:
 t=core[c['case_id']];assert t['training_outcome']==c['training_outcome'];cases.append(dict(c,previously_accepted_frozen_Test=t,calibration_changes_semantic_model_revision=True))
assert len(cases)==3 and sum(c['source_files']for c in cases)==3048 and sum(c['source_bytes']for c in cases)==1163922235
v=dict(kind='timelearner_BASE12_three_original_Rs_Train_archive_acceptance',schema_version=1,UTC=now,original_plan_stages=[2,10,11],source_publication_root='b75cb990bf3899543353f1b92d2618e7910a96af',predeclared_requirement=q['predeclared_requirement'],producer=dict(job=q['job_id'],control_commit='aa69d1b3232e21971ff999a1a2a652f1c7adc183',request_sha256='92fc02c8ac6668bab6fbbeef18b409f8e62534bc84701a4b27148d11ab7bd087',unit_state=prod['unit'],catalogue=prod['files']['terminal.json']['catalogue'],named_catalogue=prod['files']['terminal.json']['named_catalogue'],bundle=cat['bundle'],primary=cat['primary'],members=3058,expanded_bytes=cat['expanded_bytes'],compressed_bytes=66291096,original_source_files=3048,original_source_bytes=1163922235,source_files_deleted=False,shared_SDK_dependency_catalogue=cat['SDK_dependency_catalogue'],all_original_sources_rehashed_after_pack=True,local_restore_verified=True,prior_archive_attempts=cat['prior_archive_attempts']),independent_reader=dict(job='Worker4-Base12-Rs3-independent-full-Train-20261205-r1',control_commit=rd['control_commit'],request_sha256=rd['request_sha256'],unit_state=reader['unit'],catalogue=reader['files']['terminal.json']['catalogue'],named_catalogue=reader['files']['terminal.json']['named_catalogue'],source_members_verified=report['source_members_verified'],production_full_Train_audits=3,actual_loaded_byte_bindings_verified=84,source_outcomes_preserved=True),cases=cases,legacy_named_catalogue_refs_materialized=cat['legacy_named_catalogue_refs_materialized'],catalogue_materialization_scope='The legacy SDK and six-Ns receipt catalogues already existed as named files. Identical verified bytes were additionally stored as immutable external objects in this producer. Original catalogue bytes, primary data and scientific results unchanged.',original_M40_kernel_receipts_retained=True,original_Native_execution_not_reattested_by_independent_reader=True,new_Native_calls=0,new_scientific_Train=False,new_Train_Test_results=False,whole_plan_complete=False)
def write(name,value):p=D/name;p.write_bytes((json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode());return dict(path=p.relative_to(R).as_posix(),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),text_newlines='LF')
a=write('Base12RsThreeOriginalTrainArchiveAccepted-20261205.json',v)
rows=[]
for c in cases:
 t=c['previously_accepted_frozen_Test'];co=t['counts'];events='; '.join(str(x).replace('.',',')for x in t['target_spikes_from_last_input_ms']);rows.append('|'+c['case_id']+'|'+str(c['source_files'])+'|'+c['training_outcome']+'|'+'/'.join(str(co[x])for x in('TP','FP','FN','TN'))+'|'+events+'|')
text='''# Три исходных Rs-обучения: полный первичный архив и независимый аудит

У трёх условий исходной12-условной серии ранее были сохранены DATA,
проверенный анализ и результаты распознавания, но полный исходный Train
оставался только в рабочем разделе disk2tb. Конкретный пробел закрыт:
все3048 исходных файлов сохранены в основном архиве4-ТБ M40 и
независимо восстановлены на .4. [Машинная приёмка](Base12RsThreeOriginalTrainArchiveAccepted-20261205.json).
Новых Train/Test не выполнялось, алгоритмы и критерии не менялись.

## Состав и проверка

В трёх исходных каталогах1163922235байт. Новый первичный комплект содержит
3058 членов, включая управляющие файлы и сохранённый первый отказ
подготовки. Сжатые данные занимают66291096байт. Файлы источников повторно
сверены после упаковки; producer выполнил полное восстановление пакета.
Исходные файлы disk2tb не удалялись.

SDK/runtime сохранены через точную зависимость на ранее опубликованный
полный комплект Branch/Rs/PSI2,5. Все три условия имеют его fingerprint
и source closure. Независимый читатель проверил все84 фазовые привязки
к28 сохранённым файлам runtime по фактическим байтам, затем выполнил
три production-аудита полных исходных Train с их JSON/CSV-наблюдениями.
Код и runtime источников не обновлялись. Исходные квитанции M40 сохраняются;
kernel-идентичность прежнего запуска на .4 заново не аттестуется.

| Условие | Исходных файлов | Исход Train | Ранее принятый Test TP/FP/FN/TN | Выход цели от последнего импульса, мс |
|---|---:|---|---|---:|
'''+ '\n'.join(rows)+'''

Test-строки взяты из [ранее завершённого независимого читателя](Core12IndependentReader-20261203.json).
Калибровка меняет semantic model hash; он отдельно сохранён вместе с
исходным Train revision. Досрочный спайк не становится распознаванием
полной пачки. Все три Train сохраняют диагностический исход и
`completed_boundary=false`; завершённое обучение и Exact не заявляются.
Ранее проверенные графики всех Test-паттернов остаются отдельным комплектом.

## Размещение и сохранённые ограничения

Относительно `/media/user/Data/Nmsdk-StructTrainExpArchive`:

- `experiments/2026-12-05/M40-Base12-Rs3-original-Train-primary-20261205-r2.json`;
- `experiments/2026-12-05/Worker4-Base12-Rs3-independent-full-Train-20261205-r1.json`.

Первая подготовка остановилась до упаковки: legacy-каталог SDK существовал
по именованному пути, но его адрес объекта ещё не был опубликован.
Во второй попытке проверены и сохранены идентичные байты этого каталога
и старой квитанции шести Ns. Оба исходных именованных каталога остались
неизменными; соответствующие адреса объектов теперь также проверены.
Первый отказ и его Git-комплект входят в новый архив. Расчёты модели
из-за ошибки оформления ссылки не повторялись.

На4-ТБ диске сохранён установленный свободный остаток не менее8ГиБ.
Перенос остальных данных disk2tb не выполнялся: консолидация остаётся
второстепенной задачей. Закрыт конкретный архивный остаток S-BASE12;
итоговая приёмка научной матрицы и всего плана0–12 проводится отдельно.
'''
p=D/'Base12RsThreeOriginalTrainArchiveAccepted-20261205.ru.md';p.write_bytes(text.encode('utf8'));b=dict(path=p.relative_to(R).as_posix(),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),text_newlines='LF')
write('Base12RsThreeOriginalTrainArchiveValidation-20261205.json',dict(kind='timelearner_BASE12_Rs3_archive_acceptance_validation',schema_version=1,UTC=now,accepted_documents=[a,b],source_cases=3,source_files=3048,source_bytes=1163922235,primary_members=3058,independent_full_Train_audits=3,actual_loaded_byte_bindings=84,source_outcomes_preserved=True,source_Test_counts_bound_to_Core12=True,scientific_data_not_recalculated=True,whole_plan_complete=False))
intro='''Актуализация05.12, следующий срез: [полный первичный архив трёх Rs Train принят](Base12RsThreeOriginalTrainArchiveAccepted-20261205.ru.md).
Все3048 исходных файлов сохранены на4-ТБ M40 и независимо восстановлены
на .4, выполнены три production-аудита и проверены84 привязки runtime.
66,3МБ сжатых данных находятся вне Git. Исходы обучения и прежние Test
не изменились; нового расчёта модели не было. Архивные задания закрыты.
Остаются итоговая requirement-to-evidence приёмка, содержательная/
библиографическая проверка обоих DOCX и заключительная интеграция плана.

'''
for name in ['README.md','ImplementationStatus.ru.md','ExperimentReadiness.ru.md']:
 p=D/name;p.write_bytes((intro+p.read_text('utf8')).encode('utf8'))
p=D/'PlanStatus-20261205.ru.md';p.write_bytes(p.read_text('utf8').replace('## Конкретные оставшиеся работы',intro+'## Конкретные оставшиеся работы',1).encode('utf8'))
p=D/'PlanStatus-20261205.json';status=json.loads(p.read_bytes());status.update(base12_three_Rs_original_Train_archive_acceptance='Base12RsThreeOriginalTrainArchiveAccepted-20261205.json',base12_three_Rs_original_source_files_archived_and_independently_read=3048,base12_three_Rs_original_full_Train_audits=3,base12_three_Rs_original_loaded_byte_bindings=84,new_Native_calls_for_BASE12_archive_followup=0,active_archive_readers_last_confirmed=0);p.write_bytes((json.dumps(status,ensure_ascii=False,indent=2)+'\n').encode())
print('created3 evidence docs and updated5 status docs')
