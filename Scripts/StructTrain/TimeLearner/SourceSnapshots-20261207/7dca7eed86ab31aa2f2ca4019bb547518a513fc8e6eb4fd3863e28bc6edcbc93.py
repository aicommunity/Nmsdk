from pathlib import Path
import copy,datetime,hashlib,json,re,subprocess
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner'
SNAPSHOT='fcb2465524f10a3f56feb5f36b83591a8bd8e377'
assert subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()==SNAPSHOT
tree=subprocess.check_output(['git','-C',str(R),'ls-tree','-r','-z',SNAPSHOT,'--','Docs/StructTrain/TimeLearner'])
blobs={}
for entry in tree.split(b'\0'):
 if not entry:continue
 meta,path=entry.split(b'\t',1);mode,kind,sha=meta.decode().split();blobs[path.decode()]=sha
sources={};bodies={}
def source(name):
 if name in sources:return name
 p=D/name;rel=p.relative_to(R).as_posix();physical=p.read_bytes();raw=physical.replace(b'\r\n',b'\n');blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
 assert blobs[rel]==blob,(name,'source differs from pinned Git snapshot')
 bodies[name]=raw.decode('utf8');sources[name]=dict(repository='root',commit=SNAPSHOT,path=rel,git_blob_sha1=blob,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),role='report_publication_snapshot_not_automatic_original_runtime')
 return name
def read(name):source(name);return json.loads(bodies[name])
tokens=('Scientific','Results','Sensitivity','Recognition','Threshold','Cadence','Predecessor','Frozen','FourthPulse','ThirdPulse','SecondPulse','TrainingComparison','Profile','Matrix','SinglePulse','StimulusSubset')
reports=sorted(p.name for p in D.glob('*.ru.md')if re.search(r'2026-?1[12]-?[0-3][0-9]',p.name)and any(t in p.name for t in tokens))
undated=['HistoricalAugustReplay.ru.md','HistoricalAugustColdStart.ru.md','PositiveN1Calibration.ru.md','PositiveN1Handoff.ru.md','N1ProtocolRobustness.ru.md','StockStoppedEvaluation.ru.md','ManagedNativeCalibrationAcceptance.ru.md','ManagedNativeCalibrationVisuals.ru.md']
assert len(reports)==194
reports=sorted(set(reports+undated))
periods=[('P01','2026-11-01','2026-11-09','Исторический replay, двухимпульсный инженерный пример и stock M=4','Saved-state replay, cold retrain, diagnostic stopped-state Test и инженерный перенос — разные роли. LT-профиль M=2 не является исходной stock-моделью M=4.'),('P02','2026-11-10','2026-11-12','Назначение вершин, перенос и восстановление незавершённых состояний','Характеризация одиночным импульсом и ответ полной пачки различаются. Заявленные исправления форматов/измерителя не становятся результатом нового завершённого Train.'),('P03','2026-11-13','2026-11-14','Полная пачка, совместная физика Branch, Ns и порог','Собственные амплитудные цели и измеренный закреплённый пик. InvalidObservation не запрещает честную диагностическую оценку состояния и не создаёт сертификат.'),('P04','2026-11-15','2026-11-17','Ограниченный поиск Ns/Rs, Fast3 и пресинаптическая физика','Разные терминальные модели и пороги не составляют чистого однофакторного сравнения бюджета. Ранний целевой спайк отдельно от оконного TP.'),('P05','2026-11-18','2026-11-20','Холодное обучение с согласованным входом и перенос физического DATA','Две Fast3-модели с TP1/FP2/TN5 относятся к собственным snapshots, не заменяются поздними моделями. Same-Matrix не является независимым положительным классом.'),('P06','2026-11-21','2026-11-23','Измеренный Ns-поиск, новые foils, порядок и предшественники','Новые отрицательные паттерны проверяются при frozen модели/пороге. Повтор исходной цели не является новым положительным классом; циклические сдвиги не равны всем перестановкам.'),('P07','2026-11-24','2026-11-28','Политики поиска, длительность/импульсы и cadence','Сдвиг/исключение закреплённого импульса, окна, reset и continuous — отдельные условия. Результаты разных графов/порогов не усредняются в общий научный PASS.'),('P08','2026-11-29','2026-11-30','Базовые двенадцать условий и optional C','Classic/Branch × Ns/Rs × Gen/PSI. Реальный C-контекст в истории отличается от конечного выбранного C0; технические отказы подготовки не являются холодным обучением.'),('P09','2026-12-01','2026-12-03','Парные физические профили, торможение и фиксированный протокол','AsymRm/Tau, частота, торможение и cadence сохраняют свои runtime/данные. Source-кредит и независимое чтение не являются новым научным повтором.'),('P10','2026-12-04','2026-12-05','Конечный научный блок и адресное закрытие происхождения','Десять дополнительных условий и два сохранённых частотных состояния получили оценку. Исправленный legacy и поздние читатели/SDK-сверки учитываются отдельно от новых Train.')]
def date_of(name):
 m=re.search(r'(2026)-?(1[12])-?([0-3][0-9])',name)
 return '-'.join(m.groups())if m else None
def period_of(name):
 date=date_of(name)
 if date is None:return 'P01'
 return next(p[0]for p in periods if p[1]<=date<=p[2])
table_records=[];report_index=[]
for name in reports:
 source(name);lines=bodies[name].splitlines();fence=None;blocks=[];i=0
 while i<len(lines):
  line=lines[i];m=re.match(r'^\s*(`{3,}|~{3,})',line)
  if m:
   marker=m.group(1)[0]
   if fence is None:fence=marker
   elif fence==marker:fence=None
   i+=1;continue
  if fence is None and line.lstrip().startswith('|'):
   j=i+1
   while j<len(lines)and lines[j].lstrip().startswith('|'):j+=1
   raw=lines[i:j]
   if len(raw)>=2 and re.fullmatch(r'[\s|:\-]+',raw[1])and '-'in raw[1]:
    heading=next((x for x in reversed(lines[:i])if x.startswith('#')),'')
    record=dict(source=name,period=period_of(name),line=i+1,heading=heading,header=raw[0],separator=raw[1],rows=[dict(line=k+1,text=lines[k])for k in range(i+2,j)],meaning='literal_reported_table_rows_not_independently_recounted_runs')
    table_records.append(record);blocks.append(len(table_records)-1)
   i=j;continue
  i+=1
 title=next((x.lstrip('#').strip()for x in lines if x.startswith('#')),'')
 report_index.append(dict(source=name,date_in_filename=date_of(name),period=period_of(name),title=title,table_indices=blocks,body_lines=len(lines),runtime_context_policy='Read original labelled provenance and linked primary; publication gitlinks do not identify actual execution. Unknown fields remain unknown.'))
typed=[]
def pointer(x,path):
 for key in path.split('/')[1:]:
  key=key.replace('~1','/').replace('~0','~');x=x[int(key)]if isinstance(x,list)else x[key]
 return x
def esc(s):return str(s).replace('~','~0').replace('/','~1')
def add_records(name,path,group,role):
 q=read(name);items=pointer(q,path)
 for key,payload in (enumerate(items)if isinstance(items,list)else items.items()):
  p=path+'/'+esc(key);counts=payload.get('counts',payload.get('Test_counts'))
  if counts is None and isinstance(payload.get('phases'),list):counts=next((v['counts']for v in payload['phases']if v['phase']=='frozen-test'),None)
  typed.append(dict(source=name,json_pointer=p,group=group,role=role,source_claim=copy.deepcopy(payload),reported_window_TP_TN_criterion=(dict(TP_at_least1=counts['TP']>=1,TN_at_least2=counts['TN']>=2,passes=counts['TP']>=1 and counts['TN']>=2,meaning='report example admission only; does not establish completion, timing, independence or distinct foil count')if counts and all(k in counts for k in('TP','TN'))else None)))
add_records('AlgorithmDescriptionEvidenceReview-20261122.json','/qualifying_examples','Nov-early-and-mid','reported_example_at_22Nov_snapshot')
add_records('AlgorithmDescriptionEvidenceReview-20261122.json','/excluded_examples','Nov-early-and-mid','reported_negative_control_at_22Nov_snapshot')
add_records('ScientificEvidenceCredit-20261203.json','/matched_base_block/rows','S-BASE12','twelve_original_conditions_confirmation_and_frozen_Test')
add_records('FrozenIndependentEvidenceCredit-20261203.json','/cases','Nov-new-negatives','fixed_model_threshold_new_negative_patterns')
add_records('ScientificProfilePairsEvidenceCredit-20261203.json','/cases','S-PROFILES8','retained_cold_source_and_diagnostic_recognition')
add_records('InhibitionFrozenRecognitionResults-20261203.json','/cases','S-INHIB20','retained_Train_and_actual_frozen_Test')
add_records('MatchedEightPhysicalSnapshotResults-20261204.json','/rows','S-LEGACY8','snapshot_comparison_with_original_invalidities_preserved')
add_records('RsCapacitanceExistingScientificCredit-20261204.json','/cases','S-CRS','retained_COn_COff_sources_no_new_Train')
add_records('RetainedFast3ClockSlotsClosed-20261205.json','/current_native_results','S-CLOCK','retained_2000Hz_diagnostic_recognition')
add_records('FinalScientificAdditionalProfiles-20261205.json','/rows','S-ADDITIONAL10','completed_finite_extra_conditions_diagnostic_Test')
for normalization in('Ns','Rs'):
 name='CorrectedClassic'+normalization+'FrozenResults-20261204.json';q=read(name);payload=pointer(q,'/terminal/phases/Test');counts=payload['metrics']['pooled_counts']
 typed.append(dict(source=name,json_pointer='/terminal/phases/Test',group='S-CORRECTED2',role='corrected_legacy_Classic_actual_Test',source_claim=copy.deepcopy(payload),reported_window_TP_TN_criterion=dict(TP_at_least1=counts['TP']>=1,TN_at_least2=counts['TN']>=2,passes=counts['TP']>=1 and counts['TN']>=2,meaning='report example admission only; does not establish completion, timing, independence or distinct foil count')))
assert len(typed)==85,len(typed)
late=[
 ('ScientificResults-2026-11-09.ru.md','next Native119/package6/export waiting','FiniteAlgorithmLifecycleRemainder-20261203.json','Поздняя scoped приёмка16 A/L; исходная инженерная неудача не стирается.'),
 ('ScientificEvidenceCredit-20261203.json','remaining_scientific_closure/new_full_scientific_matrix_case_list_frozen','FinalScientificMatrixComposition-20261204.json','Конечный состав позже зафиксирован; не запускать новую декартову матрицу по старому false.'),
 ('ScientificEvidenceCredit-20261203.json','remaining_scientific_closure/active_L8','FiniteAlgorithmLifecycleRemainder-20261203.json','L8 принят отдельно, прежнее active не является живым процессом.'),
 ('FrozenIndependentEvidenceCredit-20261203.json','Classic-Ns-new-foil27 old restoration pending','ClassicNs27IndependentRestoration-20261203.json','Исходный98-членный комплект независимо восстановлен без Train.'),
 ('ScientificProfilePairsEvidenceCredit-20261203.json','Classic Rs Asym recognition archive and source pair','ClassicRsAsymExisting24VisualAccepted-20261205.json','235 членов/24 наблюдения/все Soma+LT и восемь просмотренных PNG.'),
 ('ScientificProfilePairsEvidenceCredit-20261203.json','Classic Rs pair full original Train independent reader','ClassicRsCpairFull8227IndependentAccepted-20261205.json','Все8227 членов и оба production Train-аудита; не заменять24 Test.'),
 ('RsCapacitanceExistingScientificCredit-20261204.json','Branch Rs COn/COff original loaded bytes','BranchRsCOnOriginalLoadedBytesAccepted-20261205.json','112 привязок к28 файлам;27 библиотек сохранены отдельным дополнением.'),
 ('RsCapacitanceExistingScientificCredit-20261204.json','Branch Rs COn/COff SDK publication','BranchRsCOnSDKPublicationAccepted-20261205.json','5307 материализованных файлов совпали с точными Git blobs восьми репозиториев; прошлое выполнение не воссоздано.'),
 ('FinalScientificMatrixComposition-20261204.json','remaining_cold_case_slots','FinalScientificAdditionalProfiles-20261205.json','Все десять исходно оставшихся условий имеют фактический Test и отдельную приёмку.'),
 ('FinalScientificMatrixComposition-20261204.json','remaining_retained_model_evaluation_slots','RetainedFast3ClockSlotsClosed-20261205.json','Два сохранённых2кГц источника оценены/прочитаны; повторного Train нет.'),
 ('InhibitionFrozenRecognitionResults-20261203.json','selected supplementary inhibition figures','FiniteInhibitionTrainClosureAndReadbacks-20261203.json','Десять выбранных правильных Soma/LT изображений и отдельные читатели зачтены в указанном охвате; не считать все изображения просмотренными.'),
 ('ScientificEvidenceCredit-20261203.json','S-BASE12 all-pattern gallery publication and selected visual QA','Core12GalleryDeclaration-20261203.json','Все12 галерей generation2 опубликованы; выбранные восемь PSI10 Soma/LT PNG просмотрены. Все изображения вручную не проверены.'),
 ('MatchedEightPhysicalSnapshotResults-20261204.json','corrected Classic Ns independent reader and selected figures','CorrectedClassicNsIndependentVisualAcceptance-20261204.json','Исправленный новый Classic/Ns имеет собственный24-пробный архив и приёмку; не заменяет исходный невалидный legacy snapshot.'),
 ('MatchedEightPhysicalSnapshotResults-20261204.json','corrected Classic Rs independent reader and selected figures','CorrectedClassicRsIndependentVisualAcceptance-20261204.json','Исправленный новый Classic/Rs имеет собственный24-пробный архив и приёмку; не приписывать ему старую отсутствующую историю.')
]
followups=[]
for src,field,accepted,note in late:
 source(src);source(accepted);followups.append(dict(earlier_source=src,earlier_scope=field,later_source=accepted,adjudication=note,does_not_change_original_measurement=True))
matrix=read('FinalScientificMatrixComposition-20261204.json')
source('HistoricalCampaignProtocolRegistry-20261205.json');source('Historical32DefectReconciliation-20261205.json');source('CurrentPropertyLedger-20261205.json')
registry=dict(kind='timelearner_november_december_scientific_evidence_protocol_registry',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),publication_snapshot=SNAPSHOT,
 purpose='Join reported November/December cohorts to Aug/Oct history without treating a report row, followup, phase or repeated deterministic replay as a new independent training.',
 source_selection=dict(directory='Docs/StructTrain/TimeLearner',dated_report_filename_regex=r'2026-?1[12]-?[0-3][0-9]',dated_filename_any_token=list(tokens),dated_reports=194,explicit_undated_reports=undated,scope_is_named_scientific_report_corpus_not_all_root_docs_or_all_git_history=True),
 sources=sources,periods=[dict(id=i,from_date=a,to_date=b,title=c,protocol_boundary=d)for i,a,b,c,d in periods],report_index=report_index,reported_tables=table_records,typed_result_records=typed,dated_source_followup_adjudications=followups,
 final_composition_blocks=matrix['existing_blocks'],
 provenance_fields_policy=dict(publication_commit='Exact pinned Root snapshot and Git blob recorded for every source; it is not guessed to be original runtime.',actual_root_recorded_gitlinks='Use original labelled runtime/source closure in the pointed source record or retained archive; not substituted by current publication closure.',physical_protocol='Read source fields/topology/effective storage/timestep/reset/order/ITI. Missing or partial fields remain unknown; historical N0/N1 spelling is preserved in source_claim.',training_role='Saved-state replay, cold train, warm continuation, threshold confirmation and frozen evaluation are not interchangeable. Table text is not automatically classified as a new run.',artifact_availability='Existing scoped restoration/readback receipts only; this registry does not reread every primary object or reattest past kernel ownership.',superseded_early_storage_prose='Early reports saying primary archives/PNG remain in Root Git describe the old policy. Current authority is external M40 archive with compact Git refs; disk2tb refs stay valid until verified migration. No heavy binaries are added by this registry.',scorer='Preserve source criterion epoch, full windows and event timing; no pooled accuracy across protocols.',normalization_terms='Ns/Rs are amplitude controls; Classic/Branch are topologies. Original N0/N1 source labels are retained without rewriting history.',early_target='Full-window TP does not imply response after complete pattern. True timing and earlier responses remain part of each source.',independence='Frozen Test after Same-Matrix calibration is not independent holdout; a repeated original target among new negatives is not a new positive class.'),
 counts=dict(source_files=len(sources),scientific_report_documents=len(report_index),dated_report_documents=194,explicit_undated_report_documents=len(undated),reported_table_blocks=len(table_records),reported_table_data_rows=sum(len(t['rows'])for t in table_records),typed_source_bindings=len(typed),chronological_periods=len(periods),late_followup_links=len(followups)),
 aggregate_independent_Train_count=None,aggregate_accuracy=None,new_Native_calls=0,new_Train=0,new_scientific_measurement=False,
 all_original_historical_claims_newly_runtime_verified=False,whole_stage1_accepted=False,whole_plan_complete=False,
 remaining=['Finish original requirement-to-evidence acceptance, including exact source/runtime aliases and mode applicability where not already accepted.','Close the separately declared S-CNS original-archive reader and selected visual check; no new Train/Test.','Finish maintained DOCX and final scientific matrix acceptance; do not expand accepted finite scope into a new Cartesian campaign.'])
out=D/'NovemberDecemberEvidenceRegistry-20261205.json';out.write_bytes((json.dumps(registry,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf8'))
print(json.dumps(dict(output=str(out),bytes=out.stat().st_size,counts=registry['counts']),ensure_ascii=False))
