from pathlib import Path
from collections import Counter
import os,json,datetime
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner')
def load(p):return json.loads(Path(p).read_bytes())
def write(n,v):(R/n).write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
a=load(R/'StructuralInhibitionScientificProgress-20261203.json');cs=a['scientific_cases'];assert len(cs)==20 and all('Test_counts'in c for c in cs.values())
now=datetime.datetime.now(datetime.timezone.utc).isoformat();working=[k for k,c in cs.items()if c['Test_counts']['TP']>=1 and c['Test_counts']['TN']>=2]
silent=[k for k,c in cs.items()if c['Test_counts']['TP']==0 and c['Test_counts']['FP']==0]
for k,c in cs.items():
 q=c['Test_counts'];assert q['TP']+q['FN']==1 and q['TN']+q['FP']==7
assert len(working)==9 and len(silent)==10
newclosed={}
for ip,j in [('17','M40-inhibition-BranchNs-Off-retained-recognition-20261203-r3'),('12','Jump12-inhibition-BranchRs-Off-retained-recognition-20261203-r1')]:
 s=load(T/('tl-user-status-'+ip+'-20261203.json'))[j];assert s['terminal.json']['all_owned_Native_groups_closed']and'MainPID=0\n'in s['unit'];newclosed[j]=s
p=load(R/'M40BranchNsOffDiskAdmission-20261203.json');p.update(Test_only_recovery_complete=True,actual_Test_only_closed_readback=newclosed['M40-inhibition-BranchNs-Off-retained-recognition-20261203-r3'],recognition_result='Retained-Branch-Ns-Gen-off-ActualResult-20261203.json');write('M40BranchNsOffDiskAdmission-20261203.json',p)
elder=load(T/'tl-user-status-11-20261203.json');reader=load(T/'tl-user-status-4-20261203.json');j='Elder-inhibition-ClassicNs-NextSeg-SegEI-Train-primaries-20261203-r2';s=elder[j]
assert s['terminal.json']['execution']=='completed'and s['terminal.json']['validity']=='valid_complete_Train_primary'and'MainPID=0\n'in s['unit']
p=load(R/'ClassicNsNextSegSegEITrainArchiveDeclaration-20261203.json');p.update(UTC=now,archive_complete=True,actual_closed_readback=s,independent_restoration_complete=False,independent_reader_readback=reader['Worker4-ClassicNs-NextSeg-SegEI-Train-independent-reader-20261203-r1']);write('ClassicNsNextSegSegEITrainArchiveDeclaration-20261203.json',p)
j='Elder-inhibition-Classic-Preinh-Train-primaries-20261203-r1';s=elder[j];assert s['terminal.json']['execution']=='completed'and'MainPID=0\n'in s['unit']
write('ClassicPreinhTwoTrainArchivesAccepted-20261203.json',dict(kind='timelearner_two_closed_Train_external_primary_publication',schema_version=1,UTC=now,case_ids=[c['case_id']for c in s['terminal.json']['cases']],actual_closed_readback=s,archive_complete=True,independent_restoration_complete=False,recognition_included=False,new_Native_calls=0,new_Train=False,whole_plan_complete=False,scientific_verdict=None))
receipt=dict(kind='timelearner_whole_plan_verified_status',schema_version=1,UTC=now,whole_plan_complete=False,complete_original_stages=[0],partial_original_stages=list(range(1,13)),completion_percentage=None,accepted_bounded_algorithm_lifecycle_contracts=16,total_bounded_algorithm_lifecycle_contracts=16,additional_H1_accepted=True,finite_inhibition_block=dict(cases=20,completed_Train_processes=20,completed_frozen_Test_models=20,complete_frozen_Test_observations=160,whole_scientific_matrix_complete=False,working_cases_by_user_definition=working,silent_NonSeparable_cases=silent,remaining_below_user_definition=['Branch-Rs-Gen-off'],source_training_outcomes=dict(Counter(c.get('training_outcome','unknown')for c in cs.values())),protocol='historical_same_matrix',independent_holdout=False,Exact_inferred_from_recognition=False,case_summary={k:{x:c[x]for x in ('training_outcome','Test_counts','target_relative_spike_times','early_target_spike_count','effective_Test_threshold','recognition_model_revision')if x in c}for k,c in cs.items()},latest_closed_readbacks=newclosed),remaining=['Complete external primary publication, independent restoration and waveform QA for all required chains','Credit remaining original scientific axes; execute bounded matched legacy/V2 cold-training comparison','Close concrete runtime parameter coverage and integrate accepted script migration400; reconcile recovery/publication evidence','Finish both scientific DOCX and inspect every page','Perform accepted child-then-root no-ff integration and verify Git closure on workers'],fleet_readback=load(T/'tl-fleet-finite-last-20261203.json'))
write('PlanStatus-20261203-late.json',receipt)
print(json.dumps(dict(completed_Test_models=len(cs),working=len(working),silent_NonSeparable=len(silent),training_outcomes=receipt['finite_inhibition_block']['source_training_outcomes'],cases=receipt['finite_inhibition_block']['case_summary']),ensure_ascii=False))
