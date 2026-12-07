from pathlib import Path
import hashlib,json,os,posixpath,re,subprocess,sys,datetime
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner';T=Path(os.environ['TEMP']).resolve(strict=True)
sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
BASE='1a841a5d169681a50c95bdd140ca675056d81e50'
P='48bfa11879afeca5c9381e77efbeb2d5236b606b'
repos={
 'Root':(str(R),BASE),
 'PulseLib':('E:/Science-Repo/pulselib-capacitance-acceptance',P),
 'Bin':('E:/Science-Repo/nmsdk-bin-integrate-20261205','74d1ca746fe2606e4b54b2b9ef873db0cd3d7b93'),
 'Rdk':('E:/Science-Repo/rdk-class-image-portability','33e9b664306b49ad93d2fd7886c249f1026407fa')}
def gb(repo,commit,path):return subprocess.check_output(['git','-C',repo,'show',commit+':'+path])
def fileentry(repository,path):
 repo,c=repos[repository];b=gb(repo,c,path)
 return dict(repository=repository,commit=c,path=path,bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=subprocess.check_output(['git','-C',repo,'rev-parse',c+':'+path],text=True).strip())
entries=[]
rootnames=['RefactoringPlan.ru.md','ControllerCapabilities.ru.md','PhysicsPropertyContracts.ru.md','ParameterContractStatusReconciliation.ru.md','ConfiguredPropertyContracts.ru.md','ParameterControlContracts.ru.md','CurrentPropertyLedger-20261205.ru.md','ScientificReportRules.ru.md','ExternalExperimentArchive.ru.md','VisualTestReports.ru.md','CurrentExperimentEntryPoints-20261205.ru.md','AlgorithmDescriptions/README.ru.md','AlgorithmReportsV7Accepted-20261205.ru.md']
for n in rootnames:entries.append(fileentry('Root','Docs/StructTrain/TimeLearner/'+n))
for n in ['Docs/Components/NNeuronTimeLearner.md','Docs/Components/NNeuronTimeLearnerBranch.md','Docs/Components/TimeLearnerControllerModes.ru.md','Docs/Components/TimeLearnerSharedLifecycle.ru.md','Docs/Analysis/TimeLearnerDelayOwnership.ru.md','Core/TimeLearner/LegacyLifecycleDiagnostics.md']:
 entries.append(fileentry('PulseLib',n))
for n in ['ClDesc/PulseLibrary/ru-RU/NNeuronTimeLearner.xml','ClDesc/PulseLibrary/ru-RU/NNeuronTimeLearnerBranch.xml']:
 entries.append(fileentry('Bin',n))
entries.append(fileentry('Rdk','Docs/Engine/NativeLifecycle.md'))
hist='Docs/Audit/TimeLearner-2026-09-26-review/evidence/CONTROLLER_V2_SPEC_FINAL_2026-10-23.ru.md'
entries.append(fileentry('Root',hist));assert 'Историческая спецификация' in gb(str(R),BASE,hist).decode('utf8')

# Newly prepended status blocks retain every byte of the old body, apart from
# the already-declared Git text LF/CRLF normalization.
pointer_names=['ImplementationStatus.ru.md','ExperimentReadiness.ru.md','PlanCompletionAudit-2026-10-25.ru.md','PlanCompletionAudit-2026-10-27.ru.md','PlanCompletionAudit-2026-11-01.ru.md','PlanCompletionAudit-2026-11-04.ru.md']
preserved=[]
for n in pointer_names:
 old=gb(str(R),BASE,'Docs/StructTrain/TimeLearner/'+n).decode('utf8').replace('\r\n','\n')
 current=(D/n).read_text('utf8').replace('\r\n','\n')
 assert current.endswith(old)and current.count('Текущая сверка06.12.2026')==1
 preserved.append(n)

intro='''> **Текущий итоговый обзор06.12.2026:** [ведомость89 требований](FinalPlanRequirementLedger-20261206.ru.md),
> [финальная научная матрица](FinalScientificMatrixCredit-20261205.ru.md) и
> [выпущенные Classic/Branch DOCX v7](AlgorithmReportsV7Accepted-20261205.ru.md).
> Содержательная и библиографическая проверка обоих DOCX завершена;
> ниже сохранены прежние датированные срезы. Финальная интеграция всей
> ведомости отслеживается отдельно от её предметного зачёта.

'''
for n in ('README.md','PlanStatus-20261205.ru.md'):
 path=D/n;b=path.read_bytes();assert 'Текущий итоговый обзор06.12.2026'.encode('utf8')not in b
 nl='\r\n'if b'\r\n'in b else'\n';path.write_bytes(intro.replace('\n',nl).encode('utf8')+b)

current='''# Заключительная сверка документации,06.12.2026

Проверены канонические источники корня, PulseLib, Bin и Rdk. Список из23
точных Git blobs находится в [квитанции](FinalDocumentationConsistency-20261206.json).
Область — действующие контракты компонентов, контроллера, параметров,
физики, ClDesc, lifecycle, хранения, измерений и научных отчётов. Это не
новое численное испытание и не переиздание исторических результатов.

В PulseLib исправлены четыре документа. Они больше не называют проверки
Delay и общего lifecycle ожидаемыми: указаны18/18 исправленных Delay
cases, первоначальные130/132 и область A/B700 CSV. Отрицательные JUnit
сохранены. Merge `48bfa11879afeca5c9381e77efbeb2d5236b606b` меняет только Docs;
production Core побайтно тот же Git tree, что у принятого Pulse70198e9.

Bin ClDesc и Rdk NativeLifecycle соответствуют уже принятой семантической
сверке; новых правок им не требуется. Общий реестр содержит235 параметров
и их применений. Значения Default отделены от эффективной storage-физики;
совместимые reserved/no-op свойства не объявлены факторами новых опытов.

Историческая CONTROLLER_V2_SPEC_FINAL уже помечена исторической и явно
перечисляет пересмотренные решения: общую амплитудную цель, автоматические
допуски, смешение Done/распознавания и robustness как условие сходимости.
Старые конфигурационные ALGORITHM/README и промежуточные отчёты сохраняют
свои версии и критерии; они не конкурируют с нынешним контрактом.

Текущие ImplementationStatus, ExperimentReadiness, индекс и старые аудиты
получили датированный указатель на поэлементную ведомость. Полные старые
тексты сохранены. Схемы данных, пороги и ранее измеренные исходы не менялись.
Выпущенные DOCX не пересобирались ради этой технической сверки.

Ведомость из89 требований сохраняет три последних пункта открытыми как
состояние начала финальной проверки. Этой квитанцией закрыта предметная
часть S12-03/S12-04; S12-05 требует публикации, --no-ff интеграции,
проверки согласованной closure и синхронизации выделенных Linux-копий.
До завершения последнего пункта вся цель не объявляется выполненной.
'''
(D/'FinalDocumentationConsistency-20261206.ru.md').write_text(current,'utf8',newline='\n')
proof=json.loads((T/'tl-final-docs-Pulse-merge-20261206.json').read_bytes())
v=dict(kind='timelearner_final_documentation_consistency_review',schema_version=1,
 UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),root_source=BASE,
 canonical_documents=entries,canonical_documents_count=len(entries),
 prior_semantic_reviews=['PropertyRequirementEvidenceAccepted-20261205.json','CurrentContractDocumentationReconciliation-20261205.json'],
 changed_Pulse_documentation=proof,Root_historical_bodies_preserved=preserved,
 semantic_document_requirements_credited=['S12-03','S12-04'],
 remaining=['S12-05:final publication/noff integration/closure and Linux reference synchronization'],
 new_tests_or_numeric_executions=0,historical_results_rewritten=False,
 all_235_arbitrary_runtime_assignment_combinations_claimed=False,whole_plan_complete=False,scientific_verdict=None)
write_json_record(D/'FinalDocumentationConsistency-20261206.json',v,output_root=D)
print(json.dumps(dict(canonical_documents=len(entries),historical_bodies_preserved=len(preserved),credited=['S12-03','S12-04'],remaining='S12-05')))
