from pathlib import Path
import datetime,json,re,subprocess
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner'
def load(p):return json.loads(Path(p).read_bytes())
def save(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
def git(*a):return subprocess.check_output(['git','-C',str(R),*a]).decode().strip()
decision=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),user_statement='принимаем порядок который ты предложил',
 accepted_order=['credit_existing_evidence','freeze_specific_gaps','targeted_fixes_and_checks','final_scientific_matrix','reports','integration'],
 original_goal_and_all_stages_0_to_12_retained=True,mathematical_targets_and_tolerances_unchanged=True)
p=load(D/'CompletionBoundaryProposal-20261202.json');p.pop('proposal_not_approved_plan_change',None)
p['user_accepted_completion_order']=decision;p['scope_changed']=False;save(D/'CompletionBoundaryProposal-20261202.json',p)
c=load(D/'ReviewedContractCoverage-20261202.json');c.pop('proposal_is_not_yet_an_approved_scope_change',None)
c['completion_order_accepted']=decision
selection=load(D/'AlgorithmRequirementNativeSelection-20261202.json');ids={i for leaf in selection['leaves'].values()for i in leaf['expected_test_ids']}
closed=load(D/'AlgorithmRequirementNativeClosed-20261202.json');failed={i for j in closed['production_junit_audit']['jobs']for i in j['failed_ids']}
baseline=c['accepted_algorithm_closure']['source_closure']['root']['head'];current=git('rev-parse','HEAD')
specs=[
 ('NativeLearnerProbeInvalidation.ClassicPhysicalResetWithUnchangedModelHash','Test_PulseLib_NativeExecution.cpp','Реальный neuron Reset при неизменном readRevision даёт Rejected, invalid observation и requiresFreshVerification.'),
 ('NativeLearnerProbeInvalidation.BranchPhysicalResetWithUnchangedModelHash','Test_PulseLib_NativeExecution.cpp','Тот же реальный physical Reset на общей ветви не сохраняет старую валидность.'),
 ('NativeLearnerProbeInvalidation.ClassicOneUlpPhysicalCapacitanceChange','Test_PulseLib_NativeExecution.cpp','Изменена реальная Capacity на nextafter при готовом компоненте; revision меняется, проба отвергается.'),
 ('NativeLearnerProbeInvalidation.ClassicNoopBuildDoesNotInvalidateProbe','Test_PulseLib_NativeExecution.cpp','Настоящий no-op Build сохраняет Completed; проверка отделяет смену состояния от одного имени вызова.'),
 ('FinalVerification.ModelChangeInvalidatesAllInputsEvenWhenSameHashIsRestored','Test_PulseLib_FinalVerification.cpp','Invalidate сбрасывает принятые входы, увеличивает epoch и отвергает прежнюю пробу даже при прежнем hash.'),
 ('BoundedTraining.LaterSharedPhysicsDamageCannotInheritLocalSuccess','Test_PulseLib_BoundedTraining.cpp','Все локальные пробы успешны, повреждение ранее готового входа выявлено итоговым проходом; Exact не наследуется.')]
anchors=[]
for case,file,review in specs:
 assert case in ids and case not in failed
 path='Tests/Integration/Libraries/'+file;text=(R/path).read_text('utf8');suite,name=case.split('.',1)
 match=re.search(r'TEST\s*\(\s*'+re.escape(suite)+r'\s*,\s*'+re.escape(name)+r'\s*\)',text);assert match
 a=git('rev-parse',baseline+':'+path);b=git('rev-parse',current+':'+path);assert a==b
 anchors.append(dict(case_id=case,path=path,line=text[:match.start()].count('\n')+1,assertion_review=review,
  baseline_root=baseline,baseline_blob=a,current_blob=b,entire_test_file_unchanged=True,
  changed_file_hunks_do_not_touch_this_reviewed_function=False,outcome='passed',basis='Closed exact-ID JUnit audit and reviewed actual interference/helper/final-verification assertions.'))
row=next(r for r in c['contracts']if r['ID']=='A5');assert row['status']=='review_existing_evidence'
row.clear();row.update(ID='A5',status='proven_in_declared_mechanism_scope',scope='Фактические изменения модели/физической истории инвалидируют измерения; позднее повреждение общей ветви не наследует локальный успех.',reviewed_evidence=anchors,remaining_within_this_scope=[],limits=['Поддержка отдельных экспериментальных профилей и все режимы исполнения учитываются в A8/L2/L4; общий механизм этим не открывается повторно.'])
c.update(proven_mechanism_contracts=6,existing_evidence_reviews_remaining=9,current_root=current,UTC=decision['UTC'])
assert sum(r['status']=='proven_in_declared_mechanism_scope'for r in c['contracts'])==6
assert sum(r['status']=='review_existing_evidence'for r in c['contracts'])==9
save(D/'ReviewedContractCoverage-20261202.json',c)
print(json.dumps(dict(completion_order_accepted=True,original_scope_changed=False,contracts=16,proven_mechanisms=6,review_remaining=9,known_missing_acceptance=1,assertion_records=sum(len(r['reviewed_evidence'])for r in c['contracts']))))
