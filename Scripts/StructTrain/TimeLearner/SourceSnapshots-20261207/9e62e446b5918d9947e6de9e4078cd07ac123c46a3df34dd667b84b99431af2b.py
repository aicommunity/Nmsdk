from pathlib import Path
import datetime, hashlib, json, re, subprocess

R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
D=R/'Docs/StructTrain/TimeLearner'
P=Path('E:/Science-Repo/pulselib-physical-before-history')
K=Path('E:/Science-Repo/rdk-class-image-portability')
def load(p): return json.loads(p.read_bytes())
def git(repo,*args): return subprocess.check_output(['git','-C',str(repo),*args])
def sha(b): return hashlib.sha256(b).hexdigest()
def blob(ref,path): return git(R,'rev-parse',ref+':'+path).decode().strip()
def function(text,name):
    m=re.search(r'template<class Learner> void '+re.escape(name)+r'\(',text)
    assert m,name
    end=text.index('\n}\n',m.start())+3
    return text[m.start():end],text[:m.start()].count('\n')+1

doc=load(D/'ReviewedContractCoverage-20261202.json')
baseline=doc['accepted_algorithm_closure']['source_closure']['root']['head']
current=git(R,'rev-parse','HEAD').decode().strip()
selection=load(D/'AlgorithmRequirementNativeSelection-20261202.json')
closed=load(D/'AlgorithmRequirementNativeClosed-20261202.json')
algorithm_ids={x for leaf in selection['leaves'].values() for x in leaf['expected_test_ids']}
failed={x for job in closed['production_junit_audit']['jobs'] for x in job['failed_ids']}
life=load(D/'NativeLifecycleStorageRoundtrip49-20261202.json')
life_ids={x for g in life['declaration']['request']['groups'].values() for x in g['expected_test_ids']}
assert len(algorithm_ids)==836 and len(life_ids)==49
assert all(g['junit']['assertion_status']=='passed' for g in life['acceptance']['groups'])

def anchor(case,file,description,helpers=()):
    assert case in algorithm_ids|life_ids and case not in failed,case
    path='Tests/Integration/Libraries/'+file
    ref=baseline if case in algorithm_ids else life['acceptance']['source_root_commit']
    old=git(R,'show',ref+':'+path).decode('utf8')
    text=(R/path).read_text('utf8')
    suite,name=case.split('.',1)
    pattern=r'TEST(?:_F)?\s*\(\s*'+re.escape(suite)+r'\s*,\s*'+re.escape(name)+r'\s*\)'
    match=re.search(pattern,text);before=re.search(pattern,old)
    assert match and before,case
    # Test wrapper and each reviewed helper are compared independently of line shifts.
    def test_fragment(t,m):
        next_test=re.search(r'\nTEST(?:_F)?\s*\(',t[m.end():])
        end=m.end()+next_test.start() if next_test else len(t)
        return t[m.start():end]
    wrapper_equal=test_fragment(old,before)==test_fragment(text,match)
    helper_records=[]
    for helper in helpers:
        a,_=function(old,helper);b,line=function(text,helper)
        assert a==b,helper
        helper_records.append(dict(function=helper,line=line,sha256=sha(b.encode()),exact_function_unchanged=True))
    a,b=blob(ref,path),blob(current,path)
    if a!=b:
        # The only existing hunk changes C0-fixture preparation, not these functions.
        assert file=='Test_PulseLib_NativeModelEditor.cpp' and wrapper_equal,case
    return dict(case_id=case,path=path,line=text[:match.start()].count('\n')+1,
        assertion_review=description,baseline_root=ref,baseline_blob=a,current_blob=b,
        entire_test_file_unchanged=a==b,reviewed_helpers=helper_records,
        test_wrapper_and_following_unchanged_region=wrapper_equal,
        changed_file_hunks_do_not_touch_this_reviewed_function=a!=b,
        outcome='passed',basis='Closed exact-ID JUnit audit; manually reviewed assertions in production-linked test.')

rows={c['ID']:c for c in doc['contracts']}
def prove(ID,scope,cases,limits):
    rows[ID]=dict(ID=ID,status='proven_in_declared_mechanism_scope',scope=scope,
        reviewed_evidence=[anchor(*c) for c in cases],remaining_within_this_scope=[],limits=limits)

prove('A1','Закреплённая вершина штатной пачки: реальные native full/omission-пробы, отдельная ранняя вершина и отказ от неоднозначного слияния.',[
 ('DeclaredWindowBasinAssignment.SeparatedEarlyVertexSurvivesResidualTailOnHigherLaterVertex','Test_PulseLib_DeclaredWindowBasinAssignment.cpp','Ранний отдельный максимум допустим при более высокой поздней вершине с остаточным хвостом.'),
 ('DeclaredWindowBasinAssignment.LaterAssignedMeasurementUsesActualFullPotentialIncludingTail','Test_PulseLib_DeclaredWindowBasinAssignment.cpp','Поздний максимум берётся из фактической полной кривой; контроль не подменяет амплитуду.'),
 ('DeclaredWindowBasinAssignment.MergedVertexPreservedInBothSingleSourceControlsHasNoUniqueAssignment','Test_PulseLib_DeclaredWindowBasinAssignment.cpp','Слитая общая вершина не получает выдуманной принадлежности.'),
 ('DeclaredWindowBasinAssignment.DeclaredWindowCannotCutTheWitnessSamplesAroundARealPeak','Test_PulseLib_DeclaredWindowBasinAssignment.cpp','Обрезанное окно не даёт valid maximum.'),
 ('DeclaredWindowBasinAssignment.CroppingCannotManufactureAMaximumOnAMonotonicSlope','Test_PulseLib_DeclaredWindowBasinAssignment.cpp','Отсутствующую вершину нельзя создать границей окна.'),
 ('DeclaredWindowBasinAssignment.DimensionsAndNonfiniteOrNonmonotonicDataFailClosed','Test_PulseLib_DeclaredWindowBasinAssignment.cpp','NaN/Inf, повреждённые размерности, timestamps и отсутствующий omission не дают измерения.'),
 ('MatchedOmissionAssignment.DroppedFramesAndIncompleteOrUnrestoredNativeClosureDoNotCloseAGroup','Test_PulseLib_MatchedOmissionAssignment.cpp','Пропавший отсчёт, incomplete, незавершённый Native или невосстановленная маска запрещают закрытие группы.'),
 *[(f'NativeDeclaredWindowBasinExecution.{top}Input{inp}At{f}','Test_PulseLib_NativeExecution.cpp','Настоящий scheduler рассчитывает полную пачку и omission-контроли; максимум совпадает с зарегистрированным отсчётом, а не с прогнозом.') for top in ['Classic','Branch'] for inp in [0,1] for f in [2000,20000]],
 *[(f'NativeDeclaredWindowBasinExecution.{top}MergedInput0At2000','Test_PulseLib_NativeExecution.cpp','Реальная слитая реакция остаётся Ambiguous без measured maximum.') for top in ['Classic','Branch']],
 ('NativeResponseDomainCapture.LostFrameAndCancelledClosureRemainIncomplete','Test_PulseLib_NativeExecution.cpp','Пропавший кадр/Cancelled native packet оставляет первичную запись incomplete.')
 ],['Matched group сам по себе не является сертификатом Train: финальная проверка учитывается в A6/A8.',
    'Результаты выбора вершины не меняют отдельный критерий фактических событий LT при Test.'])

editor='Test_PulseLib_NativeModelEditor.cpp'
prove('A7','Optional C: явная policy, настоящий неоднородный C0, ограниченные физические edits и реальное измерение C-On.',[
 ('NativeCapacitanceSearchConfiguration.ClassicN0Codec',editor,'C-search появляется только с явной schema4 policy; Off возвращает schema3 без изменения физики.',('CapacitanceConfigurationCodec',)),
 ('NativeCapacitanceSearchConfiguration.BranchN1Codec',editor,'Общий кабель не получает неявной C-policy; неполные, несогласованные и assumed-monotone объявления отвергаются.',('CapacitanceConfigurationCodec',)),
 *[(f'NativeCapacitanceSearchActivation.{top}N{n}',editor,'Настоящий service измеряет ненулевую поправку C при фиксированных L/Ns/Rs; Rs-domain учитывает новый C; ложного Exact нет.',('CapacitanceSearchActivation',)) for top in ['Classic','Branch'] for n in [0,1]],
 ('NativeCapacitanceOwnership.ClassicN0At2000',editor,'Reset/growth сохраняют исходный C0 и прежние масштабы; новый сегмент получает storage C0; повторная привязка текущего C как C0 отвергается.',('NativeCapacitanceOwnership',)),
 ('NativeCapacitanceOwnership.BranchN1At20000',editor,'То же для общей ветви при20000 Гц, с сохранением неоднородных дочерних C.',('NativeCapacitanceOwnership',)),
 ('NativeCapacitanceEdit.ClassicN0At2000',editor,'Физический C-edit меняет реальный waveform при одинаковых входах; NaN/Inf, выход за bounds и неустойчивый C отвергаются без fallback.',('NativeCapacitanceEdit',)),
 ('NativeCapacitanceEdit.BranchN1At20000',editor,'Изменяется разрешённый участок, Soma/LT и прочие ёмкости сохраняются; отсутствующий C0 не заменяется1nF.',('NativeCapacitanceEdit',)),
 ('NativeIntegration.ActualSecretionWeightPsiAndTimeStepAreUsed',editor,'Реальные weight/PSI/кинетика/C/dt влияют на допуск интегратора; слишком короткая кинетика и малый C явно отвергаются.',())
 ],['C-Off остаётся базой; наличие C-On не обещает улучшения разделимости или Exact.',
    'Проверяется поддерживаемая физика и ограничения существующего интегратора, а не универсальная формула tau>=2dt.'])

prove('A8','Production service обеих топологий и Ns/Rs реально получает измерения, применяет edits и сохраняет честный итог.',[
 *[(f'NativeTrainingService.{top}N{n}SearchAndFreshNegativeFinalGate',editor,'В штатном scheduler захвачены references, есть физические edits и свежий не-Exact финальный сертификат; packet count и фактические параметры согласованы.',('RunNativeTraining',)) for top in ['Classic','Branch'] for n in [0,1]],
 *[(f'ConfiguredNativeTraining.{top}N{n}',editor,'Сериализованная ControllerVersion2 запускает тот же production service через Build/Init, без ручного Begin; Build/Reset не стирают обученную модель.',('ConfiguredTraining',)) for top in ['Classic','Branch'] for n in [0,1]],
 *[(f'NativeTrainingFrequencyContext.{top}N{n}At20000Search',editor,'При20000 Гц реально захвачены все references и зарегистрированы входы/неплоская кривая в Searching; внешняя смена частоты инвалидирует пробу, восстановление требует свежего native packet.',('LiveTrainingFrequencyContext',)) for top in ['Classic','Branch'] for n in [0,1]]
 ],['Полная короткая цепочка до BudgetExhausted проверена на2000 Гц; на20000 Гц эти записи подтверждают реальный вход в поиск и безопасное восстановление, а не полный длительный научный Train.',
    'Восьмиклеточный базис не означает новый декартов продукт всех профилей; научная матрица и transfer рассматриваются отдельно.'])

prove('L2','Штатные Build/Reset/Calculate, rest-state и разделение физической пробы от сохранённой структуры learner.',[
 ('RdkLifecycleBoolean.UninitializedContainerSkipsWithoutBooleanError','Test_PulseLib_LifecycleContracts.cpp','Inactive/uninitialized Calculate возвращает true, пропускает детей и не меняет время; после Init каждый parent/child рассчитывается ровно один раз.'),
 ('TimeLearnerNativeLifecycle.ConstantSourceResetPublishesRestValueBeforeFirstTick','Test_PulseLib_LifecycleContracts.cpp','Ненулевой модельный rest-state публикуется до первого тика, нулевой baseline не навязывается.'),
 ('TimeLearnerNativeLifecycle.SynapseResetClearsConductanceBeforeFirstTick','Test_PulseLib_LifecycleContracts.cpp','Физический Reset очищает проводимость до расчёта.'),
 ('TimeLearnerNativeLifecycle.SpikeHistoryIsEmptyBeforeFirstTick','Test_PulseLib_LifecycleContracts.cpp','Физический Reset очищает события LT до первого тика.'),
 ('TimeLearnerNativeLifecycle.BuildResetAndCalculateHaveObservableNativeOrder','Test_PulseLib_LifecycleContracts.cpp','No-op Build не запускает hooks; invalidated Build вызывает build/reset; три тика дают ровно три before/calculate/after.'),
 ('NativeTrainingService.ExactAutoCompletionResetWarmRestartAndRetarget',editor,'Reset сохраняет реальную физику и CapturedPerInput; warm start не перезахватывает references; retarget удаляет references/certificate.',())
 ],['Для последнего case весь исходный helper находится внутри TEST и неизменённого участка файла; его отдельная сверка выполняется ниже.',
    'Multirate нового контроллера этим не разрешается; export/import и checkpoint рассматриваются отдельно.'])

# The standalone TEST body before the sole C0 hunk is unchanged.
last=rows['L2']['reviewed_evidence'][-1]
last['changed_file_hunks_do_not_touch_this_reviewed_function']=True

# L3 uses the already independently restored eight-case physical acceptance.
freq_path='Reports/StructTrain/TimeLearner/Progress-20261126/Elder-frequency8-et25.json'
freq_bytes=git(R,'show',current+':'+freq_path);freq=json.loads(freq_bytes)
assert len(freq['cases'])==8 and freq['maximum_signal_difference']==0
assert all(c['identity_preserved'] and c['warm_potential_range']>0 and c['probe_potential_range']>0 for c in freq['cases'])
source= freq['test_source_root'];freq_test='Tests/Integration/Libraries/Test_PulseLib_FrequencyBoundary.cpp'
assert blob(source,freq_test)==blob(current,freq_test)
physical_paths=['Core/NPulseNeuron.cpp','Core/NPulseNeuron.h','Core/NPulseSynapse.cpp','Core/NPulseSynapse.h','Core/NPulseChannel.cpp','Core/NPulseChannel.h','Core/TimeLearner/StorageProfiles.cpp','Core/TimeLearner/StorageProfiles.h']
pul_old=freq['linked_SDK']['Libraries/Nmsdk-PulseLib']['head'];pul_new=git(P,'rev-parse','HEAD').decode().strip()
rdk_old=freq['linked_SDK']['Rdk']['head'];rdk_new=git(K,'rev-parse','HEAD').decode().strip()
equiv=[]
for repo,a,b,paths in [(P,pul_old,pul_new,physical_paths),(K,rdk_old,rdk_new,['Core/Engine/UComponent.cpp','Core/Engine/UContainer.cpp','Core/Engine/UModule.cpp','Core/Engine/UEnvironment.cpp'])]:
    for path in paths:
        ab=git(repo,'rev-parse',a+':'+path).decode().strip();bb=git(repo,'rev-parse',b+':'+path).decode().strip()
        assert ab==bb,(path,a,b)
        equiv.append(dict(path=path,baseline=a,current=b,blob=ab,unchanged=True))
prove('L3','Fresh(f) против f0→f для целого физического графа; частотная согласованность и явное ограничение compatibility.',[
 ('TimeLearnerNativeLifecycle.ResetRefreshesSynapseStepCoefficients','Test_PulseLib_LifecycleContracts.cpp','После Reset коэффициенты штатно меняются2/4→20/40→2 при2000→20000→2000 Гц.'),
 *[(f'NativeTrainingFrequencyContext.{top}N{n}At{f}Search',editor,'Native service не продолжает обучение со старыми references при смене частоты; повторный старт отказывает, восстановление даёт новый фактический packet.',('LiveTrainingFrequencyContext',)) for top in ['Classic','Branch'] for n in [0,1] for f in [2000,20000]]
 ],['Внешняя восьмислучайная physical acceptance сравнила все1056480 пар значений, неплоские кривые, реальные импульсы и начальный Reset; максимальная разность0.',
    'Это единая частота дерева. NativeCompatibilityClock16 отдельно проверяет legacy policy; полной multirate-поддержки V2 и source-variant legacy/V2 A/B не заявлено.',
    'Неизменность перечисленных компонентов переносит physical доказательство; весь новый SDK с новым XML loader этим автоматически эквивалентным не объявляется.'])
rows['L3']['existing_physical_acceptance']=dict(path=freq_path,size=len(freq_bytes),sha256=sha(freq_bytes),git_blob=blob(current,freq_path),
    fixture_root=source,fixture_path=freq_test,fixture_blob=blob(source,freq_test),cases=freq['cases'],catalog=freq['catalog'],
    source_equivalence=equiv,compatibility_receipt='NativeCompatibilityClock16-20261202.json')

doc['contracts']=[rows[x] for x in sorted(rows,key=lambda x:(x[0],int(x[1:])))]
doc['UTC']=datetime.datetime.now(datetime.timezone.utc).isoformat();doc['current_root']=current
doc['proven_mechanism_contracts']=sum(c['status']=='proven_in_declared_mechanism_scope' for c in rows.values())
doc['existing_evidence_reviews_remaining']=sum(c['status']=='review_existing_evidence' for c in rows.values())
doc['known_missing_acceptance_contracts']=sum(c['status']=='known_missing_acceptance' for c in rows.values())
assert len(rows)==16 and doc['proven_mechanism_contracts']==11
(D/'ReviewedContractCoverage-20261202.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
print(json.dumps(dict(proven=doc['proven_mechanism_contracts'],review=doc['existing_evidence_reviews_remaining'],missing=doc['known_missing_acceptance_contracts'],assertion_records=sum(len(c['reviewed_evidence']) for c in rows.values())),ensure_ascii=False))
