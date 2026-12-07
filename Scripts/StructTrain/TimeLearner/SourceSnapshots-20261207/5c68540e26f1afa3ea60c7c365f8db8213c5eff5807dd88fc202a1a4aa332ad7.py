from pathlib import Path
import datetime,hashlib,json,os,re,subprocess
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner'
def load(p):return json.loads(Path(p).read_bytes())
def save(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
def git(*a):return subprocess.check_output(['git','-C',str(R),*a]).decode('utf8').strip()
closure=load(T/'tl-accepted-requirement-closures-20261202.json');baseline=closure['source_closure']['root']['head'];current=git('rev-parse','HEAD')
closed=load(D/'AlgorithmRequirementNativeClosed-20261202.json');selection=load(D/'AlgorithmRequirementNativeSelection-20261202.json')
algorithm_ids={i for leaf in selection['leaves'].values()for i in leaf['expected_test_ids']}
assert len(algorithm_ids)==836 and closed['passed']==834 and closed['failed']==2 and closed['skipped']==0
assert closure['request']==closed['production_junit_audit']['jobs'][0]['request']
lifecycle=load(D/'NativeLifecycleStorageRoundtrip49-20261202.json');life_ids={i for g in lifecycle['declaration']['request']['groups'].values()for i in g['expected_test_ids']};assert len(life_ids)==49
failed={i for j in closed['production_junit_audit']['jobs']for i in j['failed_ids']}
cpp='Tests/Integration/Libraries/'
def anchor(case,file,description):
 suite,name=case.split('.',1);p=R/cpp/file;text=p.read_text('utf8')
 match=re.search(r'TEST\s*\(\s*'+re.escape(suite)+r'\s*,\s*'+re.escape(name)+r'\s*\)',text);assert match,case
 assert case in algorithm_ids|life_ids and case not in failed,case
 old_root=baseline if case in algorithm_ids else lifecycle['acceptance']['source_root_commit']
 a=git('rev-parse',old_root+':'+cpp+file);b=git('rev-parse',current+':'+cpp+file)
 if a!=b:
  assert file=='Test_PulseLib_NativeModelEditor.cpp'and text[:match.start()].count('\n')+1<6400
  diff=git('diff','--unified=0',old_root,current,'--',cpp+file)
  hunks=[int(m.group(1))for m in re.finditer(r'^@@ -\d+(?:,\d+)? \+(\d+)',diff,re.M)]
  assert hunks and min(hunks)>6400
 return dict(case_id=case,path=cpp+file,line=text[:match.start()].count('\n')+1,assertion_review=description,
  baseline_root=old_root,baseline_blob=a,current_blob=b,entire_test_file_unchanged=a==b,
  changed_file_hunks_do_not_touch_this_reviewed_function=a!=b,
  outcome='passed',basis='Closed exact-ID JUnit audit; manually reviewed assertions in production-linked test.')
rows=[]
def proven(ID,scope,cases,notes):rows.append(dict(ID=ID,status='proven_in_declared_mechanism_scope',scope=scope,reviewed_evidence=[anchor(*c)for c in cases],remaining_within_this_scope=[],limits=notes))
proven('A2','Ограниченный измеренный поиск целой длины; прогноз не является доказательством.',[
 ('MeasuredLengthSearch.BracketUsesOnlyAnUnmeasuredBoundedInteger','Test_PulseLib_MeasuredLengthSearch.cpp','В bracket предлагается только неизмеренное допустимое целое; результат у границы ограничен.'),
 ('MeasuredLengthSearch.NonmonotoneFlatAndAmbiguousIntervalsKeepEnumeration','Test_PulseLib_MeasuredLengthSearch.cpp','Немонотонный/плоский/неопределённый интервал не создаёт интерполированного решения.'),
 ('BoundedTraining.MeasuredNonmonotoneLengthsAndFixedAnchorRequireFreshAllInputGate','Test_PulseLib_BoundedTraining.cpp','Обе routing-топологии измеряют немонотонный отклик, сохраняют опору и получают Exact только со свежим полным сертификатом.')],
 ['Физическое исполнение edits учитывается отдельно в A8/L4; эти controlled observations не выдаются за научный нейронный результат.'])
proven('A3','Дискретный Ns-поиск, повторяемость и оценка cap по действительному остатку.',[
 ('MeasuredSynapseCountSearch.AdjacentLocalBracketsDoNotAssumeGlobalMonotonicity','Test_PulseLib_MeasuredSynapseCountSearch.cpp','Принимаются только соседние измеренные смены знака; разные локальные brackets сохраняются.'),
 ('MeasuredSynapseCountSearch.KnownInconsistentNonmonotoneOrTimingInvalidMeasurementsUseFallback','Test_PulseLib_MeasuredSynapseCountSearch.cpp','Неповторяемые, немонотонные и timing-invalid данные запрещают fitted jump.'),
 ('BoundedTrainingN0LengthNeighborhood.StableRequiredRepeatsPrecedeEveryLengthProposal','Test_PulseLib_MeasuredSynapseCountSearch.cpp','Каждый кандидат действительно потреблён дважды; проверены последовательность и IDs повторов для обеих топологий.'),
 ('BoundedTrainingN0Repeats.Cap128CanPassWithTwoActualMeasurements','Test_PulseLib_BoundedTraining.cpp','Ns128 может дать Exact при реально выполненных повторах.'),
 ('BoundedTraining.Ns128IsJudgedByActualResidualAndQuantizationNeverBecomesExact','Test_PulseLib_BoundedTraining.cpp','Одинаковый cap даёт разные исходы по измеренному остатку; неподходящий остаток остаётся BudgetExhausted.')],
 ['Core/TimeLearner/BoundedTraining.cpp:1015–1030 вручную сверён: endpoints всех локальных families выбираются через Rank, а не максимальный Ns.'])
proven('A4','Индивидуальные положительные Rs domains, ограниченное измеренное refinement и Native-применение.',[
 ('MeasuredResistanceSearch.NonmonotoneTimingInvalidAndInconsistentRepeatDataKeepMeshFallback','Test_PulseLib_MeasuredResistanceSearch.cpp','Интерполяция не применяется по неподходящим измерениям.'),
 ('MeasuredResistanceSearch.EffectiveBoundsExcludeOldPointsAndInvalidNumbersCannotProposeAnEdit','Test_PulseLib_MeasuredResistanceSearch.cpp','Изменённые bounds отбрасывают старые точки, NaN/неверные границы не дают edit.'),
 ('BoundedTraining.IndependentResistanceBoundsAndNoCommonIntersection','Test_PulseLib_BoundedTraining.cpp','Три непересекающихся интервала успешно используются независимо; опорный Rs не меняется.'),
 ('NativeResistanceDomains.ClassicSearchUsesEffectiveDomain20000','Test_PulseLib_NativeModelEditor.cpp','Реальный service физически измеряет эффективную нижнюю границу при20000 Гц.'),
 ('NativeResistanceDomains.BranchSearchUsesEffectiveDomain','Test_PulseLib_NativeModelEditor.cpp','То же для общей ветви при2000 Гц; должны быть edits и измерения, а не только returncode.')],
 ['Используется ограниченная область поддерживаемого интегратора и моделей; универсальная достижимость допуска не заявляется.'])
proven('A6','Свежая совместная проверка исходных допусков и честное завершение.',[
 ('FinalVerification.RequiresEveryInputAndMeasuredReferenceForDimensionsOneThroughSix','Test_PulseLib_FinalVerification.cpp','Проверены все входы обеих routing-топологий для размерностей1..6.'),
 ('FinalVerification.LocalSuccessDoesNotReplaceFreshGlobalSweep','Test_PulseLib_FinalVerification.cpp','Один принятый вход общей ветви не создаёт сертификат; неверный последующий input invalid.'),
 ('FinalVerification.DoesNotReplaceOriginalTolerancesWithPercentOrOneTimeStep','Test_PulseLib_FinalVerification.cpp','Реальный остаток2e-5 отвергнут при допуске1e-5; SyncTolerance применяется явно.'),
 ('FinalVerification.CapturedPerInputUsesRawPotentialNotChangedBaselineDeviation','Test_PulseLib_FinalVerification.cpp','Сохраняется собственная raw-цель каждого входа при изменении baseline.'),
 ('FinalVerification.ExternalStopAndBudgetExhaustionCannotIssueExact','Test_PulseLib_FinalVerification.cpp','Внешняя остановка и предел проб не дают Exact.'),
 ('FinalVerification.CertificateBindsReferencesCriteriaEpochAndSoloState','Test_PulseLib_FinalVerification.cpp','Изменение tolerances/references/epoch/solo-recognition делает старый сертификат неприменимым.')],
 ['Сходимость всех научных Train не является следствием этой приёмки.'])
proven('L1','Изоляция образа storage, обнаружение коллизии и native fresh/reuse.',[
 ('TimeLearnerClassImages.OwnsSeparateImageAndAllowsEquivalentAliasRegistration','Test_PulseLib_ClassImages.cpp','Изменение исходного экземпляра не меняет зарегистрированный образ; эквивалентная регистрация идемпотентна.'),
 ('TimeLearnerClassImages.CollisionCannotChangeAlreadyCreatedInstances','Test_PulseLib_ClassImages.cpp','Иная ёмкость под тем же именем отвергается image_name_collision; прежний экземпляр сохраняется.'),
 ('TimeLearnerNativeLifecycle.StorageImageSurvivesFreshTakeAndReuse','Test_PulseLib_LifecycleContracts.cpp','Два Take/Return без стирающего Default сохраняют Capacity и внутренний массив/указатель канала.')],
 ['Охват конкретных экспериментальных storage-профилей дополнительно относится к A8/L4 и научной матрице; механизм регистрации этим не открывается повторно.'])
pending={
 'A1':('review_existing_evidence','Прочитать NativeDeclaredWindowBasin/MatchedOmission assertions и связать реальный waveform-путь с уже прочитанными36 unit-кейсами; нового дефекта не установлено.'),
 'A5':('review_existing_evidence','Сверить Native interference helper и реальные invalidation/owner-reset assertions; отдельные wrapper-имена и core FinalVerification уже найдены.'),
 'A7':('review_existing_evidence','Сопоставить191 существующую C/integration-проверку с Off, heterogeneous C0, общим кабелем и численной областью; не назначать новый набор до этой сверки.'),
 'A8':('review_existing_evidence','Свести реальный Native service/configured scope двух нормализаций, топологий и частот, а не считать unit DriveTraining доказательством cable dynamics.'),
 'L2':('review_existing_evidence','Rdk trace и rest-state assertions прочитаны; дополнить связью с learner Reset сохранённой обученной структуры и scheduler ownership.'),
 'L3':('review_existing_evidence','Свести8 физических частотных переходов,16 live frequency cases и compatibility clock policy; coefficient-reset assertion уже прочитан.'),
 'L4':('review_existing_evidence','Сопоставить actual growth cases с сохранением индивидуальных Rs/C и heterogeneous storage; нового общего growth-дефекта не установлено.'),
 'L5':('review_existing_evidence','Native Copy/XML с параметрами, links/order и ненулевой одинаковой волной прочитаны; завершить связь с versioned full-state negative/roundtrip scope и DATA4 R6.'),
 'L6':('review_existing_evidence','Сопоставить уже принятые conversion и PostTune корпуса с повторным импортом/Build, clipping и неизменяемым solo-источником.'),
 'L7':('review_existing_evidence','Проверить assertions существующих reset/retarget/warm/cancel cases и boundary continuation; отсутствие отдельной записи в ведомости не означает отсутствие теста.'),
 'L8':('known_missing_acceptance','Большой Console Train DATA4 R6 сейчас жив; Console/Live отказ после физической записи требует отдельной реальной приёмки.18+5 fixtures эту общую часть не закрывают.')}
for ID,(status,remaining)in pending.items():rows.append(dict(ID=ID,status=status,reviewed_evidence=[],remaining=[remaining],new_defect_asserted=False))
rows.sort(key=lambda r:(r['ID'][0],int(r['ID'][1:])))
assert len(rows)==16
evidence=dict(kind='timelearner_reviewed_algorithm_lifecycle_contract_coverage',schema_version=1,
 UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),proposal_is_not_yet_an_approved_scope_change=True,
 approved_original_scope_retained=True,contracts=rows,proven_mechanism_contracts=5,existing_evidence_reviews_remaining=10,known_missing_acceptance_contracts=1,
 accepted_algorithm_closure=closure,algorithm_selection='AlgorithmRequirementNativeSelection-20261202.json',
 actual_algorithm_result='AlgorithmRequirementNativeClosed-20261202.json',lifecycle_result='NativeLifecycleStorageRoundtrip49-20261202.json',
 current_root=current,source_equivalence='CompletionBoundaryProposal-20261202.json',
 new_tests_run_for_this_mapping=0,new_Train_for_this_mapping=False,whole_stage7_complete=False,whole_plan_complete=False,scientific_verdict=None)
save(D/'ReviewedContractCoverage-20261202.json',evidence)
# Record completed Rs figures without changing the reader's historical terminal.
jobs=load(T/'tl-current-galleries-and-Ns36-20261202.json');m40=next(r['result']for r in jobs if r['name']=='M40')
assert all(r['terminal.json']['value']['execution']=='completed'for r in m40)
assert m40[0]['terminal.json']['value']['soma_figures']==m40[0]['terminal.json']['value']['LT_figures']==128
rs=load(D/'ClassicRsLong16IndependentReader-20261202.json')
rs['gallery_completion_20261202']=dict(render=m40[0]['terminal.json'],publication=m40[1]['terminal.json'],visually_reviewed=False,new_Native_calls=0)
save(D/'ClassicRsLong16IndependentReader-20261202.json',rs)
worker4=next(r['result']for r in jobs if r['name']=='Worker4');gate=worker4[0]
assert gate['terminal.json']['value']['testsRun']==36 and gate['tests.json']['value']['errors']==gate['tests.json']['value']['failures']==gate['tests.json']['value']['skipped']==0
decl=load(D/'ClassicNsBalancedShort16Declared-20261202.json');decl['passed_source_gate_20261202']=gate;decl['latest_scientific_job_readback']=worker4[1]
save(D/'ClassicNsBalancedShort16Declared-20261202.json',decl)
print(json.dumps(dict(contracts=16,proven_mechanisms=5,existing_evidence_review=10,known_missing_acceptance=1,selected_assertion_records=sum(len(r['reviewed_evidence'])for r in rows),new_tests=0,Rs_figures=256,Ns_source_gate_passed=36)))
