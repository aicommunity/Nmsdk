from pathlib import Path
import json,os,sys,datetime,hashlib,subprocess
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner';T=Path(os.environ['TEMP']).resolve(strict=True)
sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
base='c9128f366631a995ee09051b3b7529306c99b7f6'
assert subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()==base
def read(name):return json.loads((T/name).read_bytes())
merge=read('tl-final-plan-review-root-merge-20261206.json')
sync=read('tl-final-plan-review-all-Linux-20261206.json')
gitclosure=read('tl-final-plan-recursive-Git-closure-accepted-20261206.json')
external=read('tl-final-plan-external-read-20261206.json')
assert merge['merge']==sync['root']==gitclosure['root']==base
assert merge['publication']=='verified'and sync['all_synchronized']and gitclosure['all_exact_child_commits_remotely_available']
assert external['all_declared_objects_verified']and external['lease_released']and not external['failures']and external['verified_objects']==294
ledger=json.loads((D/'FinalPlanRequirementLedger-20261206.json').read_bytes())
assert len(ledger['requirements'])==89 and ledger['pending_requirements']==['S12-03','S12-04','S12-05']
consistency=json.loads((D/'FinalDocumentationConsistency-20261206.json').read_bytes())
assert consistency['canonical_documents_count']==23
status=[]
for row in ledger['requirements']:
 status.append(dict(ID=row['ID'],accepted=True,source='FinalPlanRequirementLedger-20261206.json'if row['ID']not in ledger['pending_requirements']else'FinalDocumentationConsistency-20261206.json'if row['ID']!='S12-05'else'current final Git/archive/readback evidence'))
limitations=[
 'Accepted finite scope is the user-approved02Dec boundary; all required axes/interactions remain credited, not every Cartesian combination.',
 '8/8 and Exact for every physical configuration are not acceptance requirements. InvalidObservation, BudgetExhausted, NonSeparable and diagnostic stopped Tests retain their original statuses.',
 'Historical August4/8–6/8 is preserved. Missing original runtime HEAD or auxiliary capture is unknown, never reconstructed from a report.',
 'Mid-probe complete dynamic resume, arbitrary multirateV2 and arbitrary unsupported physics are not claimed. Declared finite boundaries and explicit refusal remain operative.',
 'Historical large export OOM and interrupted Fast3 history remain negative evidence; this is not a guarantee of unbounded export memory.',
 'No causal superiority of C-trim or LT physics is inferred from unmatched profiles; full independent/permutation/ITI generalization is not claimed.',
 'Heavy objects remain outside Git. Existing verified disk2tb locations remain valid; consolidation to M40 is secondary and has not removed unique data.',
 'Windows8/14 remain allocated to the other study; final synchronization uses the four currently assigned Linux hosts without changing their execution checkouts.'
]
result=dict(kind='timelearner_original_refactoring_plan_final_acceptance',schema_version=1,
 UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),accepted_source_root=base,
 accepted_scope='Original stages0–12 with subsequent explicit user clarifications and02Dec finite acceptance order',
 requirements=status,requirements_count=89,accepted_requirements=89,remaining_original_requirements=[],
 stages=[dict(stage=i,accepted=True,requirements=[r['ID']for r in ledger['requirements']if r['stage']==i])for i in range(13)],
 accepted_source_records=['Stage01Accepted-20261205.json','ReviewedContractCoverage-20261202.json','AlgorithmLifecycleAccepted-20261203.ru.md','MixedInhibitionAccepted-20261203.ru.md','LegacyLifecycleBoolAccepted-20261205.ru.md','NeuronBuildModeCoverageAccepted-20261205.ru.md','Stage09Accepted-20261205.json','FinalScientificMatrixCredit-20261205.json','AlgorithmReportsV7Accepted-20261205.json','FinalDocumentationConsistency-20261206.json'],
 root_noff_merge=merge,Linux_ref_synchronization=sync,recursive_gitlink_availability=gitclosure,
 final_archive_read=dict(actor_commit=external['actor_commit'],lease_token=external['lease_token'],lease_released=True,
     verified_objects=external['verified_objects'],verified_bytes=external['verified_bytes'],wall_seconds=external['wall_seconds'],
     full_digest_reads=external['whole_object_reads'],failures=[],heartbeat_errors=[],
     readback_sha256=hashlib.sha256((T/'tl-final-plan-external-read-20261206.json').read_bytes()).hexdigest()),
 numerical_code_changed_by_final_audit=False,new_Native_calls=0,new_scientific_measurements=0,
 heavy_files_added_to_Git=False,limitations=limitations,
 original_plan_content_and_acceptance_complete=True,whole_plan_complete=True,
 this_receipt_requires_final_noff_publication=True,scientific_verdict=None)
write_json_record(D/'FinalPlanAccepted-20261206.json',result,output_root=D)

text='''# Итоговая приёмка плана TimeLearner,06.12.2026

Исходный план этапов0–12 принят в согласованной конечной области.
Проверены89 требований; открытых требований исходного плана не осталось.
Это завершение рефакторинга, проверки воспроизводимости и фиксированной
научной матрицы. Оно не означает8/8 для любой модели или Exact каждого Train.
[Точная итоговая квитанция](FinalPlanAccepted-20261206.json) содержит
поэлементный зачёт и исходные ограничения.

| Этапы | Итог |
|---|---|
|0|Начальные и последующие согласованные merge/gitlinks проверены; использованы --no-ff commits|
|1|История и волны аудитов,32 прежних дефекта и235 строк параметров разобраны|
|2–3|Изолированные runtime, строгие наблюдения/scorer и внешние первичные архивы приняты|
|4–5|Native lifecycle/storage/growth, полный перенос модели и boundary continuation приняты|
|6–8|Общий контроллер, измеренный поиск, свежая final verification, conversion/PostTune/calibration приняты по A1–A8/L1–L8/H1 и адресным поздним исправлениям|
|9–10|Корневой пакет,467 записей миграции, условия/owned-процессы/ресурсы/recovery и fail-closed публикация проверены|
|11|Фиксированные12 блоков,10 дополнительных холодных условий и2 сохранённых частотных контроля зачтены; отрицательные результаты сохранены|
|12|Каноническая документация сверена; выпущены актуальные Classic/Branch DOCX v7|

Предметная ведомость и точные источники —
[89 требований](FinalPlanRequirementLedger-20261206.ru.md).
Три последних открытых пункта в той датированной ведомости отражают начало
финальной сверки. S12-03/S12-04 закрыты
[проверкой документации](FinalDocumentationConsistency-20261206.ru.md),
S12-05 — опубликованной интеграцией и проверками ниже. Сам исторический
срез ведомости не переписан задним числом.

Проверенный согласованный Root —`c9128f366631a995ee09051b3b7529306c99b7f6`;
PulseLib —`48bfa11879afeca5c9381e77efbeb2d5236b606b`, Bin —
`74d1ca746fe2606e4b54b2b9ef873db0cd3d7b93`, Rdk —
`33e9b664306b49ad93d2fd7886c249f1026407fa`.
Все семь дочерних commits доступны из origin. Для Hardware старый gitlink
не является вершиной нынешней ветки; его доступность отдельно подтверждена
получением точного SHA в изолированную временную Git-базу.

На Elder, M40, .12 и .4 сверены develop/dendr_timelearner в пяти Root и
пяти PulseLib Git-базах, а также неизменённые Bin/Rdk refs. Исполняемые HEAD,
индексы и runtime сохранены. Windows8/14 не затронуты по текущему
распределению машин. Пользовательская E:/Science-Repo/nmsdk-git не менялась.

Последнее чтение архива на M40 проверило полные SHA-256 всех294 уникальных
внешних объектов, связанных с источниками итоговой матрицы, миграцией и
научными документами:1 353 201 295 байт, без ошибок. Резерв освобождён.
Предшествующая проверка64 точных Git blobs и независимые содержательные
читатели сохранены; новое чтение целостности не названо новым научным опытом.

## Научный результат и границы

Исторические августовские4/8–6/8 воспроизведены и не отменены более строгими
протоколами. Современная матрица содержит работающие примеры по принятому
условию TP≥1/TN≥2, включая случаи с одним или нулём FP, а также валидные
отрицательные результаты. Ранний целевой спайк отдельно отмечается даже
при положительном presence-критерии. Число TP не заменяет проверку момента
срабатывания, формы отклика и ложных ответов.

При Train сохраняется максимум закреплённого импульса, CapturedPerInput и
опорный индексM−1; при Test анализируются весь отклик и реальные спайки.
Численные допуски не повышались ради приёмки. Не обещаются все перестановки,
любые ITI, произвольный multirateV2, возобновление посреди физической пробы
или неограниченный по памяти экспорт. Исходные OOM, interrupted history и
неизвестные исторические runtime сведения остаются явно обозначенными.

## Документы и дальнейшая работа

Готовая пара и архив воспроизведения описаны в
[приёмке DOCX v7](AlgorithmReportsV7Accepted-20261205.ru.md):77 и71 страница,
все148 страниц проверены. Модели, primary data и полные рисунки находятся
во внешнем M40-архиве; тяжёлые файлы в Git не возвращены. Disk2tb остаётся
действительным для ранее проверенных каталогов; его консолидация второстепенна.

Следующее исследование других исторических длительностей оформляется
отдельным планом. Оно не добавляет остаток к завершённому рефакторингу.
Финальная публикация этой квитанции выполняется отдельным --no-ff merge
без изменения численного кода и ранее принятых научных данных.
'''
(D/'FinalPlanAccepted-20261206.ru.md').write_text(text,'utf8',newline='\n')

# Current navigation changes only; old bodies stay byte-for-byte preserved.
head='''> **План принят06.12.2026:** [итог этапов0–12 и границы](FinalPlanAccepted-20261206.ru.md),
> [машинная квитанция89/89](FinalPlanAccepted-20261206.json).
> Старые открытые статусы ниже относятся к своим датированным срезам.

'''
for n in ('ImplementationStatus.ru.md','ExperimentReadiness.ru.md','README.md','PlanStatus-20261205.ru.md','PlanCompletionAudit-2026-10-25.ru.md','PlanCompletionAudit-2026-10-27.ru.md','PlanCompletionAudit-2026-11-01.ru.md','PlanCompletionAudit-2026-11-04.ru.md'):
 p=D/n;b=p.read_bytes();assert 'План принят06.12.2026'.encode('utf8')not in b
 nl='\r\n'if b'\r\n'in b else'\n';p.write_bytes(head.replace('\n',nl).encode('utf8')+b)
print(json.dumps(dict(requirements=89,accepted=89,remaining=[],external_objects_verified=294,source_root=base,whole_plan_complete=True,receipt_publication_pending=True)))
