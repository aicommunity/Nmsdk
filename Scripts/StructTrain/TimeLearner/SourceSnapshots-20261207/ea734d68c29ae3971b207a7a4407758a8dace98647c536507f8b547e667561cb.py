from pathlib import Path
import os,json,datetime
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner'
def load(n):return json.loads((T/n).read_bytes())
def dump(n,v):(D/n).write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
jobs=load('tl-three-final-jobs-20261205.json');cli=jobs['4'];arc=load('tl-final-migration467-primary-current-20261205.json');neg=load('tl-final-migration467-archive-negatives-20261205.json');cpp=load('tl-final-direct16-recovery-r2-primary-result-20261205.json')
assert cli['terminal.json']['source_records_verified']==467 and cli['tests.json']['testsRun']==1
assert cli['tests.json']['skipped']==cli['tests.json']['failures']==cli['tests.json']['errors']==0
assert arc['terminal.json']['execution']=='completed'
for key,reason in [('missing-parent',"EvidenceError('acceptance_archive_reused_packet_path')"),('unused-parent',"EvidenceError('acceptance_archive_unused_reused_control')")]:
 assert neg[key]['failure']['reason']==reason and sorted(neg[key]['files'])==['failure.json','worker.log']
assert cpp['terminal.json']['tests']==dict(tests=16,failures=0,errors=0,disabled=0,skipped=0)
source=load('tl-migration467-prepared-20261205.json')
dump('Final467ScriptRetirementServerAcceptance-20261205.json',dict(kind='timelearner_final467_script_source_and_component_acceptance',schema_version=1,UTC=now,
 source_root=source['target_root'],source_Bin=source['Bin'],source_PulseLib=source['PulseLib'],source_Rdk='33e9b664306b49ad93d2fd7886c249f1026407fa',
 actual_migration_test=cli['tests.json'],actual_migration_terminal=cli['terminal.json'],
 exact_source_records=467,retired_records=460,moved_records=7,
 generic_scope='GenericScriptScopeReview-20261205.json',
 actual_migration_primary=arc['terminal.json'],migration_primary_details=arc['catalogue.json'],
 primary_collector_source_root=json.loads((T/'Worker4-migration467-primary-multiple-source-controls-20261205-r1-controls/request.json').read_bytes())['actor_commit'],
 primary_collector_negative_controls=neg,
 actual_direct_component_gate=cpp['terminal.json'],component_primary=cpp['catalogue.json'],
 original_component_postcheck_failure=jobs['11']['failure.json'],
 original_component_archive_failure=load('tl-final-direct16-recovery-primary-result-20261205.json')['failure.json'],
 component_scope='13 unchanged Rdk GUI plus3 direct PostTune/router cases; no extracted-method body and no learner scheduler/lifecycle equivalence claim.',
 component_dependency_scope='Exact242-file physical GoogleTest source retained. Existing dependency Git alternates were broken and were not repaired; upstream Git provenance is not attested.',
 independent_restoration_of_new467_and_component_archives=False,
 production_CLI_documentation_closure_complete=False,whole_stage9_complete=False,whole_plan_complete=False,scientific_verdict=None))
(D/'Final467ScriptRetirementServerAcceptance-20261205.ru.md').write_text('''# Серверная приёмка последних инструментов:467 записей

Проверены все467 записей Git migration manifest:460 retired и7 moved.
Production `history verify-migration` на .4 подтвердил точные исходные
blobs/байты и отсутствие каждого старого пути. Восстановление одного старого
CSV entrypoint в отдельной metadata fixture вызвало ожидаемый отказ; сами
исторические инструменты не материализовывались и не запускались.
Фактический результат:1 test,0 skips/errors/failures.

Полный первичный архив этой проверки содержит62 файла,49935784Б.
Production collector сохранил не только новые controls, но и все повторно
использованные Git packets из принятых комплектов400 и463. Для двух каталогов
задана явная allowlist. Два реальных отрицательных контроля отвергли
неразрешённого родителя пакета и лишний, неиспользованный каталог. В обоих
случаях записаны только failure.json и worker.log: публикация не началась.

На Elder текущий standalone CMake собрал настоящие production-исходники
PostTune и GUI. Прошли все16 cases:13 GUI и3 PostTune/router, без пропусков,
disabled, ошибок или отказов. Извлечение Analyzer/Delay методов не вызывалось.
Ошибочная завершающая сверка потребовала невыбранный `.gitattributes` из
полного projection inventory. Отдельная проверка штатного selected(prefixes)
подтвердила все выбранные исходники и исходные XML-результаты; tests не
повторялись. Первоначальный отказ и последующий отказ архивации сохранены.

Комплект этой приёмки содержит279 файлов,10243127Б, включая полный точный
физический GoogleTest source:242 файла,3944990Б. У старой dependency-копии
повреждены Git alternates; они не исправлялись. Архив обеспечивает исходные
байты для воспроизведения сборки, но не подтверждает её upstream Git-историю.
Эти16 component tests не доказывают весь lifecycle, обучение или научную
сходимость TimeLearner.

[Точные commits, счётчики, ошибки и внешние объекты](Final467ScriptRetirementServerAcceptance-20261205.json).
[Поимённая классификация оставшихся общих инструментов](GenericScriptScopeReview-20261205.ru.md).
[Контракт сборщика первичных архивов](AcceptancePrimaryArchive.ru.md).

Независимое восстановление двух новых архивов и общая проверка текущего CLI
и документации ещё не завершены. Manifest complete=false сохранён; весь
этап9 и полный план этим документом не объявляются выполненными.
''','utf8')
s=load('tl-final-ClassicNsFast-timeout-snapshot-20261205.json')
imported=load('tl-final-ClassicNsFast-native-import-actual-model-20261205.json')
request=json.loads((T/'Jump12-final-ClassicNs-Fast3-DATA4-audit-and-native-import-20261205-r2-controls/request.json').read_bytes())
dump('FinalClassicNsFast3InterruptedExport-20261205.json',dict(kind='timelearner_final_ClassicNsFast3_interrupted_publication_and_native_recovery',schema_version=1,UTC=now,
 source_job='M40-final-Classic-Ns-Fast3-cold-20261204-r1',source_records=s['records'],source_execution=s['process-result.json'],
 physical_audit=s['physical_audit'],physical_source_boundary=s['source_boundary'],actual_parameters=s['parameters'],
 observed_probes=434,full_history_audit_complete=False,source_training_outcome='budget_exhausted',
 interruption_location_observation='Captured SIGTERM stack includes QCryptographicHash::hash, NmsdkWorker::Write and PublishCheckedNativeCompositeArchive; stage durations and root IO cause are not inferred.',
 model_revision=s['physical_audit']['model_revision'],native_import=imported,import_controller=request,
 import_controls_commit='4ba1a71974eae20a84309665e9c18f7cbef4f98a',
 original_cross_host_inspection_failure='r1 import preparation rejected contained_worker_epoch_changed before any Native. r2 binds fresh closure observed on original M40; original inspector was not weakened.',
 baseline_job='Jump12-final-ClassicNs-Fast3-DATA4-baseline8-20261205-r1',baseline_control_commit='e69e32f646929768f11ee923d23f8400eb91b323',
 baseline_last_observed=load('tl-final-ClassicNsFast-baseline-current-20261205.json'),
 auxiliary_baseline_controller_ceiling_correction=load('tl-final-ClassicNsFast-baseline-controller-ceiling-20261205.json'),
 source_primary_job='M40-final-ClassicNs-Fast3-interrupted-source-primary-20261205-r1',source_primary_control_commit='720ac2f98234a2d3c1b03e373daa82d78012ac54',
 source_primary_dispatch=load('M40-final-ClassicNs-Fast3-interrupted-source-primary-20261205-r1-dispatch.json'),
 new_Train=False,source_original_failure_preserved=True,training_certificate_created=False,
 classification_result_available=False,whole_plan_complete=False,scientific_verdict=None))
(D/'FinalClassicNsFast3InterruptedExport-20261205.ru.md').write_text('''# Последний Classic/Ns/Fast3: прерывание публикации и восстановление модели

Нативный процесс холодного Train на M40 остановлен по объявленному пределу
33000с. Его исход —timeout, runtime provenance —incomplete_loaded_files.
Полная история не имеет завершённой execution-приёмки. В момент SIGTERM
stack trace содержит Write/PublishCheckedNativeCompositeArchive и
QCryptographicHash::hash. Это указывает наблюдавшийся участок исполнения;
без отдельных часов этапов нельзя установить длительность публикации или
приписать остановку конкретному IO-причинному механизму.

До дорогого экспорта сохранён закрытый DATA4 размером20788697Б. Он прошёл
production-проверку целостности и несёт исход budget_exhausted и434
наблюдённых пробы. Эти434 не объявляются заново проверенной полной историей.
Фактические L/Ns четырёх входов:241/13;201/11;1/1;1/1, Rs=86МОм.
Порог100; профиль Fast3 без дополнительной LT-мембраны,2000Гц,M=4.

Штатный нативный identity import на .12 завершён с закрытой группой и
подтверждённым physical roundtrip. Ревизия модели сохранена:
`3bc6410557f2a39247aa6b9ae32ff69cd28807549ac36e2f88a23e5eea4af546`.
Никакого нового Train, сертификата или восстановления отсутствующего
исходного runtime capture не происходило. Первоначальная попытка подготовки
ошибочно проверяла M40 binding на .12; её отказ до Native сохранён.
Исправленная постановка использует свежую квитанцию закрытия на самом M40.

Отдельный frozen baseline восьми паттернов запущен на .12 с полной записью
окон2с и reset-per-trial. Порог ещё не выбран и классификационный результат
этого нового состояния ещё не принят. Если будет предложен Same-Matrix
кандидат, потребуются реальное подтверждение и отдельный frozen Test.
Все доступные исходные файлы, включая частичную публикацию и отрицательные
статусы, отдельно архивируются на M40; исходники и данные не удаляются.

[Файлы, hashes, исходы и новые управляющие commits](FinalClassicNsFast3InterruptedExport-20261205.json).
Последующие terminal/primary receipts должны уточнить эту датированную запись;
слова о работающем baseline не являются утверждением о его будущем состоянии.
''','utf8')
print('recorded467 gate,16 direct cases and external primaries; recorded final timeout/native identity recovery without scientific success claim')
