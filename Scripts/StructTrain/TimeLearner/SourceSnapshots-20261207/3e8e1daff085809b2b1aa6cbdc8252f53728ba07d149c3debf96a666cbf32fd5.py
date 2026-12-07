from pathlib import Path
import os,json,hashlib,subprocess,datetime
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner';P=Path('E:/Science-Repo/pulselib-capacitance-acceptance')
def git(root,*a):return subprocess.check_output(['git','-C',str(root),*a])
def rec(p):raw=p.read_bytes().replace(b'\r\n',b'\n');return dict(path=p.relative_to(R).as_posix(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),text_newlines='LF')
def write(name,v):p=D/name;p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode());return rec(p)
def md(name,s):p=D/name;p.write_bytes(s.encode('utf8'));return rec(p)
assert git(R,'rev-parse','HEAD').decode().strip()=='1533e5ebdf7c72ceedaed9295f01f0ab7b67b641'
v=json.loads((T/'tl-current-scalar4-and-A3-publication-verification-20261205.json').read_bytes());reader=json.loads((T/'tl-current-scalar4-reader-latest-20261205.json').read_bytes());report=reader['files']['report.json'];assert reader['files']['terminal.json']['execution']=='completed'and'MainPID=0\n'in reader['unit'];assert report['actual_JUnit_cases']==4 and report['valid_primary_probes']==8 and report['semantic_model_hashes_verified']==4
raw=git(R,'show','HEAD:Tests/Integration/Libraries/Test_PulseLib_NativeModelEditor.cpp');assert len(raw)==589120 and hashlib.sha256(raw).hexdigest()=='5aefc415a00736401736c05ef9ca8aadd00a286b183c1f4307b37fa0f39afa65'
delta=git(P,'diff','--name-only','61e76f1edb5fe683574bfc899e2513ac25f32595','70198e9f477c8ca178d2d496da3ba71e240f6556','--','Core').decode().splitlines();assert delta==['Core/TimeLearner/LegacyLifecycleDiagnostics.md']
now=datetime.datetime.now(datetime.timezone.utc).isoformat();primary,independent=v['scalar'];q=json.loads((T/'tl-control-M40-neuron-scalar-mode-current4-20261205-r1/request.json').read_bytes());rn=json.loads((T/'tl-Worker4-current-scalar4-independent-20261205-r1-dispatch.json').read_bytes())
accepted=dict(kind='timelearner_neuron_build_mode_evidence_acceptance',schema_version=1,UTC=now,publication_source_root='1533e5ebdf7c72ceedaed9295f01f0ab7b67b641',current_PulseLib='70198e9f477c8ca178d2d496da3ba71e240f6556',current_Rdk='33e9b664306b49ad93d2fd7886c249f1026407fa',current_Bin='74d1ca746fe2606e4b54b2b9ef873db0cd3d7b93',Core_delta_from_tested_runtime=delta,production_Cpp_Core_unchanged=True,Core_trees_are_not_identical_due_to_documentation=True,historical_A3=v['historical_A3'],historical_A3_scope='Original version:29/29 on each Elder and M40, not a new current-version58-test execution. Includes neuron0/1/2, learner0/1,2000/20000Hz, growth/preservation/response and six inputs.',current_addressed_gate=dict(job='M40-neuron-scalar-mode-current4-20261205-r1',control_commit='fbc45f6c0a6e3aca35eafda57749087acbbfddea',request_sha256='4d474f2a8b0eeadb13f0451dbf424c79d28a7c580ee17d8251e328cfff1b0a51',expected_test_ids=q['expected_test_ids'],observed_tests=4,failures=0,errors=0,skips=0,fixture=dict(path=q['test_fixture']['path'],bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),blob=q['test_fixture']['blob']),SDK_source_closure=primary['value']['source_closure'],runtime_executable=primary['value']['runtime_executable'],native_output=q['native_output'],JUnit_sha256='a81f69f92040050ef43d3295c4006f7bb0b338257a7bf47975edce9ffc7e47a6',assertion_scope=report['cases'][0]['native_assertions']),primary=dict(catalogue=primary['catalogue'],named_catalogue='experiments/2026-12-05/M40-neuron-scalar-mode-current4-primary-20261205-r2.json',bundle=primary['value']['bundle'],archive=primary['value']['primary'],members=122,expanded_bytes=112602741,compressed_bytes=28545940,actual_loaded_files=28,all_actual_loaded_bytes_and_compiler_preserved=True,SDK_source_dependency_catalogue=primary['value']['SDK_source_dependency_catalogue'],archive_preparation_r1_failure_retained=True),independent_reader=dict(job='Worker4-current-scalar4-independent-20261205-r1',control_commit=rn['control_commit'],request_sha256=rn['request_sha256'],unit_state=reader['unit'],catalogue=independent['catalogue'],named_catalogue='experiments/2026-12-05/Worker4-current-scalar4-independent-20261205-r1.json',bundle=independent['value']['bundle'],archive=independent['value']['primary'],report=report),all_external_references_rehashed_on_M40=True,new_algorithm_changes=False,new_scientific_Train=False,new_Native_calls_for_reader=0,whole_plan_complete=False,limitations=['Historical A3 retains original code versions; old tests are not relabelled as current execution.','Current four cases cover the addressed scalar-mode path, not every parameter combination.','Original native-group closure receipt retained. Outer administrative controller cgroup not reattested by reader.','Integration waveform validity is not a selectivity or Exact-training certificate.'])
a=write('NeuronBuildModeCoverageAccepted-20261205.json',accepted)
b=md('NeuronBuildModeCoverageAccepted-20261205.ru.md','''# Приёмка режимов построения нейрона:05.12.2026

Адресный пробел по текущему scalar-режиму закрыт. На M40 прошли четыре
существующие production-linked проверки Classic/Branch ×2000/20000Гц,
без failures/errors/skips. Алгоритмы обучения и критерии не менялись.
[Машинная приёмка и внешние ссылки](NeuronBuildModeCoverageAccepted-20261205.json).

## Текущая проверка

Все четыре сценария используют learner `StructureBuildMode=1` и neuron
`StructureBuildMode=1`. Настоящая пачка M=2 даёт валидное измерение до
и после изменения модели. Индивидуальное Rs увеличивается в1,1раза,
ёмкость `Dendrite1_1.ExcChannel` становится1,41нФ. Принудительный штатный
setter класса и Build сохраняют указатели нейрона/Dataset, индивидуальные
параметры, неоднородность и отдельную физику LT. Reset и UnInit→Init
сохраняют semantic model hash; конечная проба снова проходит.
Возврат `true` не служит единственным критерием: проверены граф, параметры,
идентичность и реальный отклик через штатный scheduler.

SDK: Root `fb617d0056336836965cb9b95131810ffe6399ac`, PulseLib
`61e76f1edb5fe683574bfc899e2513ac25f32595`, Rdk
`33e9b664306b49ad93d2fd7886c249f1026407fa`. Принятый PulseLib
`70198e9f477c8ca178d2d496da3ba71e240f6556` отличается внутри Core только
документом LegacyLifecycleDiagnostics.md; production C++ совпадает.
Сам Core tree hash из-за документа различается. Точные исходники,
fixture blob, compiler, flags и runtime —в JSON приёмки.

## Зачёт прежних результатов

Повторно прочитаны исходные JUnit и runtime A3 из внешнего архива:
29/29 на Elder и29/29 на M40, все cases реально run/completed, без skips.
Они включают neuron modes0/1/2, learner0/1,2000/20000Гц, шесть входов,
Ns/inhibition и холодный service. Их Root
`c1f90650bf7e5e01b848fbb5a278950ae927e641` и остальные исходные версии
сохранены: это доказательства своего снимка, а не новый58-case прогон.
[Исходная приёмка A1/A2/A3 и ограничения](NativeModelBuilder.ru.md).
Полный повтор A3 без конкретного нового риска не назначался.

## Архив и независимая проверка

На4-ТБ M40 сохранены122 файла,112602741байт несжатых данных,
28545940байт XZ. Включены все28 реально загруженных файлов, compiler,
fixture, первичные пробы и три Git-комплекта управления. Сохранён первый
отказ подготовки публикации; он не потребовал повторения Native.

На .4 независимо восстановлены все122 файла. Production-аудитор проверил
восемь полных JSON/CSV-проб, отдельно пересчитаны четыре semantic model
hash и сверены все28 runtime-файлов. Оба контроллера и Native закрыты.
Новые научные Train/Test не выполнялись; архивный читатель не запускает
модель. Исходная квитанция закрытия Native сохраняется, прежняя внешняя
administrative cgroup задним числом не аттестуется.

Каталоги относительно `/media/user/Data/Nmsdk-StructTrainExpArchive`:

- `experiments/2026-12-05/M40-neuron-scalar-mode-current4-primary-20261205-r2.json`;
- `experiments/2026-12-05/Worker4-current-scalar4-independent-20261205-r1.json`.

Это конечная приёмка адресного lifecycle-пути. Она не доказывает
разделимость паттернов, Exact или завершение всего плана0–12.
''')
six=json.loads((T/'tl-six-Ns-final-ref-check-20261205.json').read_bytes());res=six['result'];assert res['all_six_original_Train_primary_archives_independently_restored_and_audited']and res['shared_SDK_dependency_byte_closure_verified'];assert len(res['cases'])==6
current=json.loads((D/'Core12IndependentReader-20261203.json').read_bytes());tests={x['case_id']:x for x in current['frozen_Test_summary']};cases=[]
for c in res['cases']:
 job=c['source_job'];prefix,_,top,*_=job.split('-');profile={'stockgen':'Gen','stockpsi25':'PSI25','stockpsi10':'PSI10'}[prefix];key=top.capitalize()+'-Ns-'+profile;ct=tests[key]
 assert c['training_outcome']==ct['training_outcome']and len(c['loaded_files'])==28
 cases.append(dict(case_id=key,source_job=job,catalogue=c['catalogue'],restored_members=c['restored_members'],source_model_revision=c['source_model_revision'],training_outcome=c['training_outcome'],completed_boundary=False,full_primary_data_audit=c['full_primary_data_audit'],shared_runtime_fingerprint=c['shared_runtime_fingerprint'],shared_source_closure_equal=True,all_actual_loaded_file_bytes_retained=True,actual_loaded_files=28,recognition_test=ct,recognition_has_calibrated_model_revision=True,original_kernel_not_reobserved_on_replay=True,cold_training_reproduced=False))
assert sum(x['restored_members']for x in cases)==6158
sixdoc=dict(kind='timelearner_base12_six_Ns_original_Train_evidence_acceptance',schema_version=1,UTC=now,original_reader_completed_on='2026-11-30T11:44:23.226122+00:00',late_pending_marker_reconciled=True,source_root='1533e5ebdf7c72ceedaed9295f01f0ab7b67b641',job=six['job'],control_commit=six['control_commit'],request_sha256=six['request_sha256'],unit_state=six['unit_state'],catalogue_record={k:six['catalogue'][k]for k in('path','size','sha256')},catalogue=dict(kind='nmsdk_structtrain_external_object',schema_version=1,archive_root='/media/user/Data/Nmsdk-StructTrainExpArchive',object='objects/sha256/59/59fec365cde4e28fe4c87342c851d21274236e9db1a8a2e7f0e3b14cae7e09a0',sha256='59fec365cde4e28fe4c87342c851d21274236e9db1a8a2e7f0e3b14cae7e09a0',bytes=1099),receipt_primary=six['catalogue']['value']['primary'],receipt_bundle=six['catalogue']['value']['bundle'],receipt_members=23,receipt_expanded_bytes=558439,original_Train_members_verified=6158,cases=cases,shared_actual_loaded_byte_records=res['cases'][0]['loaded_files'],shared_SDK_source_catalogue='experiments/2026-11-30/M40-BranchRs-PSI25-complete-Train-primary-20261130.json',source_metadata_rechecked_on_worker4=True,source_receipt_objects_rehashed=True,original_full_Train_and_loaded_byte_audit_credited_not_repeated=True,recognition_source=rec(D/'Core12IndependentReader-20261203.json'),figures_and_selected_QA_are_separate_bindings=True,original_native_execution_not_reattested=True,new_scientific_Train=False,new_Native_calls=0,whole_plan_complete=False)
c=write('Base12NsOriginalTrainEvidenceAccepted-20261205.json',sixdoc)
d=md('Base12NsOriginalTrainEvidenceAccepted-20261205.ru.md','''# Шесть исходных Ns-обучений: зачёт выполненной независимой проверки

В срезе30.11 осталась отметка ожидания независимого чтения шести исходных
Ns Train. Фактическое задание завершилось ещё30.11 в11:44:23UTC. Теперь
прочитаны его результат и внешний каталог, проверены request/control Git,
нулевой MainPID, hashes квитанции и метаданные шести исходных архивов.
[Полные ссылки, условия и ограничения](Base12NsOriginalTrainEvidenceAccepted-20261205.json).
Повторного обучения либо повторного восстановления многогигабайтных
исходных данных не потребовалось.

На .4 тогда независимо восстановлены6158 исходных файлов шести Train,
выполнен production-аудит каждого. Сверены runtime fingerprint,
source closure и байты всех28 загруженных файлов с полным сохранённым
SDK-архивом Branch/Rs/PSI2,5. Общие файлы не дублируются в шести архивах;
их точная зависимость и оригинальные SHA сохранены.

| Топология | Профиль | Исходных файлов | Исход обучения | Отдельный Test TP/FP/FN/TN | Выход цели от последнего импульса |
|---|---|---:|---|---|---:|
|Classic|Gen|1313|BudgetExhausted|1/3/0/4|−226,5мс|
|Branch|Gen|741|InvalidObservation|1/3/0/4|−227,5мс|
|Classic|PSI2,5|1311|BudgetExhausted|1/3/0/4|−221,5мс|
|Branch|PSI2,5|741|InvalidObservation|1/3/0/4|−221,5мс|
|Classic|PSI10|1311|BudgetExhausted|1/3/0/4|−215мс|
|Branch|PSI10|741|InvalidObservation|1/3/0/4|−215мс|

Test-строки взяты из [ранее принятого независимого читателя12 условий](Core12IndependentReader-20261203.json).
Пороговая калибровка меняет конечный semantic model hash; Train revision
не подставляется вместо recognition revision. Досрочный целевой спайк
сохраняется: оконный TP не доказывает распознавание всей пачки.
Все шесть результатов диагностические; завершённая граница и Exact
не заявляются. Производные Soma/LT-графики и выбранная визуальная
приёмка учитываются отдельно от полного Train-архива.

Каталог квитанции находится на4-ТБ M40 относительно основного архива:
`experiments/2026-11-30/M40-six-Ns-original-Train-and-shared-SDK-independent-replay4-20261130.json`.
Он содержит23 файла,558439байт несжатых данных,17692байт XZ и ссылается
на все шесть исходных комплектов. Исторический источник не менялся.
Читатель подтверждает сохранность и соответствие данных, не повторяет
Native и не переаттестует прежнюю kernel-идентичность на другом сервере.
Это закрывает конкретную устаревшую пометку ожидания; полный план0–12
остаётся открытым.
''')
write('NeuronModeAndBaseNsEvidenceValidation-20261205.json',dict(kind='timelearner_mode_and_base12_existing_evidence_binding_validation',schema_version=1,UTC=now,accepted_documents=[a,b,c,d],all_original_A3_case_sets_29_per_host=True,actual_current_scalar_case_set_4=True,independent_current_probes_8=True,all_current_model_hashes_4=True,all_current_loaded_bytes_28=True,six_original_Ns_cases_6=True,original_Train_members_6158=True,counts_and_event_times_bound_to_Core12_reader=True,external_receipt_refs_rehashed=True,original_scientific_outcomes_unchanged=True,whole_plan_complete=False))
intro='''Актуализация05.12, текущая приёмка: [scalar-путь neuron mode1 проверен на текущем SDK](NeuronBuildModeCoverageAccepted-20261205.ru.md):
4/4 Native, восемь независимых JSON/CSV-проб, четыре semantic model hash,
все28 runtime-файлов. Исходные A3 29/29 на каждом сервере прочитаны
и зачтены в своих версиях. [Шесть исходных Ns Train также уже независимо проверены](Base12NsOriginalTrainEvidenceAccepted-20261205.ru.md):
6158 файлов, шесть production-аудитов и общий SDK; старое ожидание закрыто.
Научные исходы и критерии не изменены. Все известные задания этого среза
закрыты; новые расчёты модели для архивного зачёта не запускались.
Полный план остаётся открытым; прежние датированные срезы ниже —история.

'''
for name in ['README.md','ImplementationStatus.ru.md','ExperimentReadiness.ru.md']:
 p=D/name;p.write_bytes((intro+p.read_text('utf8')).encode('utf8'))
p=D/'PlanStatus-20261205.ru.md';p.write_bytes(p.read_text('utf8').replace('## Конкретные оставшиеся работы',intro+'## Конкретные оставшиеся работы',1).encode('utf8'))
p=D/'PlanStatus-20261205.json';status=json.loads(p.read_bytes());status.update(current_neuron_mode1_acceptance='NeuronBuildModeCoverageAccepted-20261205.json',current_neuron_mode1_native_cases=4,current_neuron_mode1_independent_probes=8,base12_six_Ns_original_Train_acceptance='Base12NsOriginalTrainEvidenceAccepted-20261205.json',base12_six_Ns_original_full_Train_reader_already_completed=True,current_mode_and_base12_binding_validation='NeuronModeAndBaseNsEvidenceValidation-20261205.json',active_archive_readers_last_confirmed=0);p.write_bytes((json.dumps(status,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
print('created5 evidence documents and updated5 status/index documents')
