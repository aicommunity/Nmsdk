from pathlib import Path
import os,json,datetime
D=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner');T=Path(os.environ['TEMP']).resolve()
proof=json.loads((T/'tl-core12-Win14-reader-current-20261203.json').read_bytes());reader=json.loads((T/'tl-core12-independent-reader-actual-20261203.json').read_bytes());publication=json.loads((T/'tl-core12-receipt-and-gallery-admission-20261203.json').read_bytes());assert proof['owner_identity_live']is False and reader['complete_observations']==192 and reader['all_original_counts_match']
rows=[]
for r in reader['cases']:
 if r['phase']!='frozen-test':continue
 target=[x for x in r['timing']['trials']if x['label']=='target'];assert len(target)==1
 rows.append(dict(case_id=r['case_id'],counts={k:r['counts'][k]for k in('TP','FP','FN','TN')},model_revision=r['model_revision'],threshold=r['threshold'],training_outcome=r['original_training_outcome'],target_spikes_from_last_input_ms=[round(1000*t,6)for t in target[0]['spike_times_from_last_input']],foil_FP_sample_ids=[x['sample_id']for x in r['timing']['trials']if x['label']=='foil'and x['declared_classification']=='FP']))
assert len(rows)==12
p=D/'Core12IndependentReader-20261203.json';d=json.loads(p.read_bytes());d.update(state='independently_read_and_prepared',actual_readback=proof,reader_object=publication['terminal.json']['reader_object'],source_reader_record=proof['terminal']['reader'],numerical_observations_checked=192,all_24_phase_counts_match=True,actual_event_timing_checked=True,frozen_Test_summary=rows,figures_complete=False,manual_visual_QA_complete=False,receipt_publication={'request':json.loads((T/'tl-core12-reader-receipt-publication-20261203.json').read_bytes())['request'],'readback':publication,'prior_failure':json.loads((T/'tl-core12-reader-receipt-current-20261203.json').read_bytes()),'closure_kind':'administrative_metadata_closeout_not_managed_recovery'},gallery_declaration='Core12GalleryDeclaration-20261203.json');p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
p=D/'Core12IndependentReader-20261203.ru.md';s=p.read_text('utf8');s+='''

Приёмка03.12: восстановлены все3380 файлов, заново проверены24 фазы
и192 предъявления. Все24 счётчика совпали с исходными; наблюдения полны,
проверены модель и порог каждого случая. Собственный процесс читателя
закрыт; пиковая committed memory по Windows Job —203698176Б при8ГиБ
пределе. Подготовлены12 внешних пакетов по16 предъявлений. Рисунки пока
имеют отдельный незавершённый статус.

В таблице приведён отдельный Test; подтверждение порога имеет те же
TP/FP/FN/TN. Время выхода отсчитывается от последнего фактического
импульса; отрицательное значение обозначает преждевременный выход.
Ns —настройка числа синапсов, Rs —настройка сопротивления.

| Условие | TP / FP / FN / TN | Время выхода от последнего импульса, мс |
|---|---|---:|
'''
for r in rows:
 c=r['counts'];s+='|'+r['case_id']+'|'+ ' / '.join(str(c[k])for k in('TP','FP','FN','TN'))+'|'+', '.join(format(v,'+g')for v in r['target_spikes_from_last_input_ms'])+'|\n'
s+='''
Девять из12 моделей отвечают до завершения паттерна. Три Classic/Rs
дают выход после последнего импульса; это необходимое временное условие,
которое само не устанавливает необходимость всех предшествующих импульсов.
Исторический критерий ответа от начала окна сохранён. Ранний целевой
выход учтён отдельно от FP на отвлекающем паттерне; результаты не
переименованы по новому критерию. Варианты с одинаковыми счётчиками
могут различаться временем выхода и откликами.

Для всех условий Same-Matrix порог подтверждён настоящим исходным
прогоном, независимый holdout не заявляется. Исходные остановки Train
`budget_exhausted/invalid_observation` сохранены. Повторный анализ
не выдаёт этим моделям сертификат совместного выполнения допусков.

Полный читатель201080Б опубликован объектом schema2 на disk2tb,
SHA256`83772ebd3bf20319d85cdab70c9430da7ece0f61559008fb6443bd2377cc639b`.
В его первой публикации ошибочно указано имя отсутствующего реестра;
отказ сохранён, повторного численного пересчёта не было. Исправленная
публикация использовала существующий `Data2-gallery-volume-20261201.sqlite3`,
источники не менялись, leases освобождены. Это отдельное обслуживание
метаданных, не приёмка общего механизма managed recovery.

[Декларация,24 фазовых результата,12 пакетов и внешние ссылки](Core12IndependentReader-20261203.json).
[Конечная серия384 наборов рисунков](Core12GalleryDeclaration-20261203.json).
''';p.write_text(s,'utf8')
p=D/'Core12RecognitionPrimary-20261203.json';d=json.loads(p.read_bytes());d.update(independent_reader_complete=True,independent_reader='Core12IndependentReader-20261203.json',independent_observations=192,figures_complete=False);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
p=D/'ScientificEvidenceCredit-20261203.json';d=json.loads(p.read_bytes());d['recognition_archive_independent_numerical_reader_complete']=True;d['recognition_independent_reader']='Core12IndependentReader-20261203.json';p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
p=D/'AcceptedCompletionOrderProgress-20261202.json';d=json.loads(p.read_bytes());d['UTC']=datetime.datetime.now(datetime.timezone.utc).isoformat();d['previous_goal_turn_classification']='progress';d['completed_now'].append('core12 independently restored on Win14:3380 files,24 phases/192 full observations; all counts and actual event timing checked;12 model-specific figure packages published');d['references']+=['Core12IndependentReader-20261203.json','Core12GalleryDeclaration-20261203.json'];p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps({'models':12,'phases':24,'observations':192,'all_counts_match':True,'figure_packages':12,'figures_complete':False}))
