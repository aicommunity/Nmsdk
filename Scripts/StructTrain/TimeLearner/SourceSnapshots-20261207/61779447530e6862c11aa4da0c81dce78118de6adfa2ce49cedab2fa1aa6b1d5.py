from pathlib import Path
import os,json,subprocess,re,hashlib,datetime
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner'
proof=json.loads((T/'tl-audit-closed-finite-native-20261202.json').read_bytes());v=json.loads((D/'ReviewedContractCoverage-20261202.json').read_bytes());rows={c['ID']:c for c in v['contracts']}
closed=json.loads((D/'AlgorithmRequirementNativeClosed-20261202.json').read_bytes());sel=json.loads((D/'AlgorithmRequirementNativeSelection-20261202.json').read_bytes());life=json.loads((D/'NativeLifecycleStorageRoundtrip49-20261202.json').read_bytes())
old_ids={x for g in sel['leaves'].values()for x in g['expected_test_ids']};life_ids={x for g in life['declaration']['request']['groups'].values()for x in g['expected_test_ids']}
failed={x for j in closed['production_junit_audit']['jobs']for x in j['failed_ids']};new_ids={c['ID']for c in proof['8']['cases']}
current=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
def gb(ref,path):return subprocess.check_output(['git','-C',str(R),'show',ref+':'+path]).decode('utf8')
def blob(ref,path):return subprocess.check_output(['git','-C',str(R),'rev-parse',ref+':'+path],text=True).strip()
def digest(s):return hashlib.sha256(s.encode('utf8')).hexdigest()
def function(text,name):
 m=re.search(r'template<class (?:Learner|Owner)> void '+re.escape(name)+r'\(',text);assert m,name
 return text[m.start():text.index('\n}\n',m.start())+3],text[:m.start()].count('\n')+1
def anchor(case,file,description,helpers=()):
 assert case in (old_ids|life_ids|new_ids) and case not in failed,case
 path='Tests/Integration/Libraries/'+file
 if case in new_ids:ref=proof['8']['terminal']['value']['source_closure']['root']['head'];basis='Closed exact15-case Windows JUnit, cooperative loaded-file capture and complete owned-process closure.'
 elif case in life_ids:ref=life['acceptance']['source_root_commit'];basis='Closed exact49-case lifecycle/storage/roundtrip acceptance.'
 else:ref=v['accepted_algorithm_closure']['source_closure']['root']['head'];basis='Closed exact836-case audit, excluding original failed IDs.'
 old=gb(ref,path);text=(R/path).read_text('utf8');suite,name=case.split('.',1);suite=suite.split('/')[-1];name=name.split('/')[0]
 pat=r'TEST(?:_P|_F)?\s*\(\s*'+re.escape(suite)+r'\s*,\s*'+re.escape(name)+r'\s*\)'
 m=re.search(pat,text);before=re.search(pat,old);assert m and before,case
 def fragment(s,match):
  end=s.index('\n}\n',match.start())+3 if '\n}\n'in s[match.start():] else len(s)
  if '{' in s[match.end():s.find('\n',match.end()) if '\n'in s[match.end():] else len(s)]:
   # One-line wrapper: compare only its entire declaration line.
   end=s.index('\n',match.start())
  return s[match.start():end]
 a,b=blob(ref,path),blob(current,path);parts=[]
 if a!=b:assert fragment(old,before)==fragment(text,m),case
 for helper in helpers:
  x,_=function(old,helper);y,line=function(text,helper);assert x==y,helper
  parts.append(dict(function=helper,line=line,sha256=digest(y),unchanged=True))
 record=dict(case_id=case,path=path,line=text[:m.start()].count('\n')+1,assertion_review=description,
  baseline_root=ref,baseline_blob=a,current_blob=b,entire_test_file_unchanged=a==b,
  test_fragment_unchanged=True,reviewed_helpers=parts,outcome='passed',basis=basis)
 if case in new_ids:
  record['accepted_case']=next(c for c in proof['8']['cases']if c['ID']==case);record['acceptance']='FiniteRemainingNativeChecks-20261202.json'
 return record
def proven(ID,scope,cases,limits):
 rows[ID]=dict(ID=ID,status='proven_in_declared_mechanism_scope',scope=scope,reviewed_evidence=[anchor(*c)for c in cases],remaining_within_this_scope=[],limits=limits)
editor='Test_PulseLib_NativeModelEditor.cpp';composite='Test_PulseLib_CompositeTraining.cpp'
proven('L4','Рост и shrink сохраняют реальные индивидуальные Rs/C; новые сегменты получают правильную неоднородную storage-физику.',[
 *[(f'NativeModelEditor.{top}N{n}_{f}',editor,'Реальный edit меняет длину и Rs, для Ns создаёт банк; Rs каждого нового синапса равен обученному значению, Soma/LT C сохраняются; до/после и shrink завершаются действительной пробой.',('CheckEdits',))for top in ['Classic','Branch']for n in [0,1]for f in [2000,20000]],
 *[(f'SingleRateBodyAndLt/ProfileGrowth.NativeGrowthAndXmlPreserveLearnedValuesAndSeparateLtPhysics/{i}','Test_PulseLib_StorageProfiles.cpp','Рост2/3→2/4→2/3 сохраняет Rs333МОм, Ns3/2 и C1.41/1.59нФ; новый сегмент имеет свой образ, C0 и PSI2.5; отдельно сохраняется LT C и native XML.')for i in range(4)],
 ('NativeBoundCapacitance.BranchN1At20000',editor,'Общий кабель сохраняет прежний heterogeneous C0/scale; при росте baseline расширяется из storage_image и восстанавливается настоящий импульсный отклик.',('BoundCapacitanceGrowth',))
 ],['Неоднородная физика проверена на объявленных реальных профилях; строка не означает научную сходимость каждого профиля матрицы.'])
proven('L5','Полный native Copy/XML и versioned state сохраняют граф, индивидуальные параметры и динамический отклик после штатного Init/Reset.',[
 ('TimeLearnerNativeRoundtrip.CopyPreservesFullGraphParametersCachesAndImpulse','Test_PulseLib_ModelRoundtrip.cpp','Асимметричный граф сохраняет узлы, связи, порядок, индивидуальные Rs/C и полный ненулевой отклик.'),
 ('TimeLearnerNativeRoundtrip.XmlPreservesFullGraphParametersCachesAndImpulse','Test_PulseLib_ModelRoundtrip.cpp','Штатный XML Load/Init сохраняет тот же граф, caches, параметры и импульсный отклик.'),
 *[(f'NativeCapacitanceStateTransport.{top}N{n}',editor,'Полный package импортируется в другой learner и отдельный процесс; сравниваются hash, индивидуальные параметры/C0, references и действительные frozen CSV; повреждённые refs/certificate/class definition отвергаются без изменения получателя.',('CapacitanceCompletedTransport','LearnedBoundary'))for top in ['Classic','Branch']for n in [0,1]],
 ('TimeLearnerModelArchive.RejectsLostGraphInformationEvenWithUpdatedFileHashes','Test_PulseLib_ModelArchive.cpp','После обновления hashes потерянные параметр, узел, класс и связь всё равно отвергаются, число storage-образов не меняется.')
 ],['DATA4 имеет отдельные18 Linux и18 Windows +5/5 corpus assertions; эта модель не является controller checkpoint и не получает training authority.',
    'Архивация нового Windows-корпуса ещё требуется; большой Console/Live путь относится к L8.'])
proven('L6','Immutable Solo→Recognition, повтор импорта/Build и clipping не повторяют умножение Rs; PostTune имеет отдельную проверенную транзакцию.',[
 ('NativeCapacitanceStateTransport.ClassicFrozenIdentity',editor,'Новый owner принимает frozen package; Build/Init/Reset и повторный import сохраняют package и параметры; Train/edit блокируются.',('CapacitanceCompletedTransport','LearnedBoundary','RecognitionOwnerChecks')),
 ('NativeCapacitanceStateTransport.BranchFrozenScaled',editor,'Branch Rs преобразуется один раз; повторный import использует immutable package, источник и storage-физика сохраняются.',('CapacitanceCompletedTransport','LearnedBoundary','RecognitionOwnerChecks')),
 ('NativePhysicalDataConversion.BranchN1UsesDeclaredReferenceDataAndNativeBounds','Test_PulseLib_PhysicalModelData.cpp','Реальная физическая конверсия с явно объявленными контрольными reference DATA даёт factors2/4 и Rs120/150МОм после clipping; повтор идентичен, исходный граф неизменен.')
 ],['Для clipping-теста reference DATA{1,2} — объявленные входы преобразования, не измеренные references успешного Train.',
    'Все5 режимов PostTune и commit/rollback/cancel/recovery приняты отдельным48-транзакционным корпусом: PostTuneNativeModeAcceptance-20261130.ru.md; M2/2000Гц, не вся научная матрицаM4.'])
rows['L6']['existing_PostTune_acceptance']=dict(document='PostTuneNativeModeAcceptance-20261130.ru.md',checkpoint='GoalProgress-20261130-SearchFactorResults-ModeAdmission.json',sources=4,transactions=48,modes=['Off','CanonRmin','FlatLastR','KeepDone','SearchSynthetic'])
proven('L7','Reset/retarget/stop и продолжение из завершённой границы сохраняют исходную цель и не создают ложную сходимость.',[
 *[(f'NativeCapacitanceStateTransport.{top}N{n}',editor,'После полного импорта completed M2/.2 boundary warm session сохраняет CapturedPerInput, не перезахватывает references, получает новые измерения и увеличивает session_attempt.',('CapacitanceCompletedTransport','LearnedBoundary'))for top in ['Classic','Branch']for n in [0,1]],
 *[(f'NativeTerminalCompositePackage.{top}FixedN{n}Stopped',composite,'Реальный terminal8 импорт/Reset/Begin доходит до нового потреблённого измерения; явный stop даёт ExternalStop, старый journal остаётся, нового certificate нет.')for top in ['Classic','Branch']for n in [0,1]],
 *[(f'NativeCompositeService.{top}RetargetInvalidatesSourceFamily',composite,'Смена target после реальных raw samples инвалидирует references/certificate/source binding и composite records.')for top in ['Classic','Branch']],
 ('NativePostTuneOwnerPolicy.RetargetIsNotOverwrittenByRollback',editor,'Попытка возврата старой PostTune-границы отвергается из-за нового training target и не стирает ни target, ни граф.')
 ],['Warm controls используют свою явно объявленную M2/.2 постановку; исходный SyncTolerance.02 научного Train не меняется.',
    'Mid-probe динамический checkpoint не обещается. Временный Test stimulus не является retarget обучающей цели.'])
v['contracts']=[rows[x]for x in sorted(rows,key=lambda x:(x[0],int(x[1:])))]
v['UTC']=datetime.datetime.now(datetime.timezone.utc).isoformat();v['current_root']=current;v['proven_mechanism_contracts']=15
v['existing_evidence_reviews_remaining']=0;v['declared_native_acceptance_contracts']=0;v['known_missing_acceptance_contracts']=1
v['new_tests_run_for_this_mapping']=15;v['independent_Windows_R6_native_tests']=18;v['independent_Windows_R6_python_corpus_tests']=5
v['whole_plan_complete']=False;v['whole_stage7_complete']=False
(D/'ReviewedContractCoverage-20261202.json').write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
print(json.dumps(dict(proven=15,remaining_acceptance='L8',records=sum(len(c['reviewed_evidence'])for c in v['contracts']),unique_cases=len({e['case_id']for c in v['contracts']for e in c['reviewed_evidence']}))))
