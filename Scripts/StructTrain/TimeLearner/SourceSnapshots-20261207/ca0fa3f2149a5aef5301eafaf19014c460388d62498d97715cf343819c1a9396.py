from pathlib import Path
import os,json,datetime,copy
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner')
def load(p):return json.loads(Path(p).read_bytes())
def write(name,value):(R/name).write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
a=load(R/'StructuralInhibitionScientificProgress-20261203.json');cases=a['scientific_cases'];results=load(R/'InhibitionFrozenRecognitionResults-20261203.json')
# Credit closed Train evidence, without converting stop statuses into convergence.
for ip,case in [('17','Classic-Ns-Gen-segment_ei'),('8','Branch-Rs-Gen-segment_ei'),('14','Branch-Ns-Preinh2_5-both')]:
 state=load(T/('tl-accepted-order-state-'+ip+'-20261203.json'))
 found=[v for row in state.values()if isinstance(row,dict)for v in row.get('executions',{}).values()]
 assert len(found)==1;ex=found[0];assert ex['completed_boundary']is False
 cases[case].update(Train='completed',Native_execution='completed',all_Native_groups_closed=True,training_outcome=ex['training_outcome'],completed_boundary=False,model_revision=ex['model_revision'],observed_UTC=state['UTC'])
 if ip=='14':
  dispatch=load(T/'tl-accepted-order-win14-dispatch-20261203.json');cases[case].update(worker='Win14',execution_job_id='Win14-inhibition-Branch-Ns-Preinh2_5-both-20261203-r1',controls_commit=dispatch['dispatch']['control_commit'],request_sha256=dispatch['request_sha256'])
cases['Classic-Ns-Gen-segment_ei']['full_primary_audit']='running on Elder; do not infer acceptance from Native exit'
segei=load(T/'tl-new-sdk-and-SegEI-result-stage5-14-20261203.json')['terminal.json']
binding=load(T/'tl-Win14-SegEI-complete-real-Test-binding-20261203.json')
row=cases['Branch-Ns-Gen-segment_ei'];case='Branch-Ns-Gen-segment_ei';test=segei['tests'][case]
row.update(Train='completed',Native_execution='completed',all_Native_groups_closed=True,training_outcome='invalid_observation',completed_boundary=False,model_revision='af6ab5b14103bddf8d38b18a6b473f2d8b88f24e6fa41b4aff30925608b9b1c3',full_history_audit_complete=True,recognition='completed actual native import/baseline8/confirmation8/separateTest8',recognition_job_id='win14-inhibition-branchns-segei-recognition-20261203-r1',recognition_controls_commit=binding['controls_commit'],recognition_request_sha256=binding['request']['sha256'],calibration='candidate actually confirmed',Test_counts=test['counts'],effective_Test_threshold=test['effective_threshold'],recognition_model_revision=test['model_revision'],model_unchanged_in_frozen_Test=True,all_recognition_Native_groups_closed=True,working_example_by_user_TP_TN_criterion=True,independent_holdout=False,target_spike_times_relative_seconds=[.253],last_target_input_relative_seconds=.480,target_response_timing='early; no complete four-pulse recognition claim',figures='independent40 reader and80 figure sets in progress on Worker4')
archive=load(T/'tl-new-sdk-and-SegEI-primary-14-20261203.json')['terminal.json'];assert archive['execution']=='completed' and archive['validity']=='valid';row.update(external_primary=archive['catalogue_object'],recognition_publication='completed external full Train/audit/recognition primary')
results['cases'][case]=copy.deepcopy(row)
new_sources=[]
for ip,case,job in [('14','Branch-Ns-Preinh2_5-both','win14-inhibition-branchns-preinh-both-recognition-20261203-r1'),('8','Branch-Rs-Gen-segment_ei','win8-inhibition-branchrs-segei-recognition-20261203-r1')]:
 state=load(T/('tl-accepted-order-followup-'+ip+'-20261203.json'))
 terminal=[v['terminal.json']for k,v in state.items()if isinstance(v,dict) and k.replace('\\','/').endswith('/jobs/'+job)]
 prepared=[v['prepared-recognition.json']for v in state.values()if isinstance(v,dict)and'prepared-recognition.json'in v]
 assert len(terminal)==len(prepared)==1;term=terminal[0];prep=prepared[0];assert term['execution']=='completed' and term['all_native_groups_closed'] and term['source_training_outcomes_unchanged']
 test=term['tests'][case];assert test['execution']=='completed'and test['validity']=='valid'and test['frozen_model_verified']and test['native_groups_closed']
 assert all(test['counts'][k]==v for k,v in dict(TP=0,FP=0,FN=1,TN=7).items())
 assert term['proposals'][case]['status']=='nonseparable'
 row=cases[case];row.update(full_history_audit_complete=True,full_primary_audit='passed on original Windows worker',recognition='completed actual native import/baseline8/separateTest8',recognition_job_id=job,recognition_controls_commit=prep['commit'],recognition_request_sha256=prep['request']['sha256'],calibration='nonseparable',Test_counts=test['counts'],effective_Test_threshold=test['effective_threshold'],recognition_model_revision=test['model_revision'],model_unchanged_in_frozen_Test=True,all_recognition_Native_groups_closed=True,working_example_by_user_TP_TN_criterion=False,independent_holdout=False)
 ar=load(T/('tl-accepted-order-archive-'+ip+'-20261203.json'))['archive_terminal'];assert ar['execution']=='completed'and ar['validity']=='valid';row.update(external_primary=ar['catalogue_object'],recognition_publication='completed external full Train/audit/recognition primary',figures='pending independent reader of this new16 observation source')
 results['cases'][case]=copy.deepcopy(row);new_sources.append(dict(case_id=case,prepared=prep,terminal=term,external_primary=ar))
# Only the next M40 Train has a verified phase=train readback at this snapshot.
case='Classic-Ns-Preinh2_5-both';d=load(T/'M40-inhibition-Classic-Ns-Preinh2_5-both-20261203-r1-dispatch.json');s=load(T/'tl-accepted-order-followup-17-20261203.json');v=[v for v in s.values()if isinstance(v,dict)and'progress.json'in v];assert len(v)==1 and v[0]['progress.json']['phase']=='train-'+case
cases[case].update(Train='running_actual_native_train',worker='M40',execution_job_id='M40-inhibition-Classic-Ns-Preinh2_5-both-20261203-r1',controls_commit=d['control_commit'],request_sha256=d['request_sha256'],last_verified_progress=v[0]['progress.json'],last_verified_owner=v[0]['owner.json'])
a.update(UTC=now,current_distinct_cases=13,completed_Native_Trains=12,running_actual_Native_Trains=1,completed_current_model_recognition_cases=list(results['cases']),current_verified_results_summary='Eight stopped models have complete actual recognition. Branch Ns NextSeg1TP/1FP/6TN at249.5ms and Branch Ns SegEI1TP/2FP/5TN at253ms are early relative to the final480ms input. Six other models remain NonSeparable and silent at100. No Exact or independent-holdout claim.',Win14_next_case_deferred=False)
a['not_started_case_ids']=[k for k,v in cases.items()if v['Train']=='not_started'];assert len(a['not_started_case_ids'])==7
a['new_sources_credited_after_accepted_order']='InhibitionSegEIAndPSIEvidenceCredit-20261203.json';a['Jump12_runtime_admission']='Jump12H1SDKPreparation-20261203.json'
results.update(UTC=now,completed_models=len(results['cases']));assert results['completed_models']==8
write('StructuralInhibitionScientificProgress-20261203.json',a);write('InhibitionFrozenRecognitionResults-20261203.json',results)
write('InhibitionSegEIAndPSIEvidenceCredit-20261203.json',dict(kind='timelearner_closed_SegEI_PSI_evidence_credit',schema_version=1,UTC=now,protocol='historical_same_matrix; reset_per_trial; complete2s windows',scientific_cases=new_sources,Branch_Ns_SegEI=dict(source_binding=binding,terminal_summary=segei,external_primary=archive,target_response_timing='single target event253ms precedes final480ms input'),new_Train_repetitions=0,original_Train_statuses_preserved=True,all_primary_bytes_outside_Git=True,independent_holdout=False,whole_plan_complete=False,scientific_verdict=None))
# The build and actual12+4 pass are separate from a broad scientific admission.
build=load(T/'tl-new-sdk-and-SegEI-primary-12-20261203.json');gate=load(T/'tl-accepted-order-state-12-20261203.json');rows=[v for v in gate.values()if isinstance(v,dict)and'terminal.json'in v];assert len(rows)==1
term=rows[0]['terminal.json'];assert term['native_tests']==12 and term['reader']==dict(testsRun=4,errors=0,failures=0,skipped=0) and term['validity']=='valid' and 'MainPID=0\n'in gate['unit']
prep=load(R/'Jump12H1SDKPreparation-20261203.json');prep.update(UTC=now,status='isolated actual C++ build and native12/reader4 completed; no new scientific Train on this runtime',actual_build_result=build['build-result.json'],build_terminal=build['terminal.json'],last_verified_kernel_state=build['unit'])
prep['next_admission'].update(Native_started=True,execution='completed',validity='valid',control=load(T/'tl-accepted-order-native12-dispatch-20261203.json'),actual_terminal=term,closed_unit=gate['unit'],primary_publication='pending')
prep['runtime_recommendation']='admitted for finite retained-model evaluation; original 60-call inhibition gate has a different runtime fingerprint and is not relabelled'
prep['new_actual_evaluation_dispatch']=load(T/'Jump12-inhibition-ClassicRs-Both-retained-recognition-20261203-r1-dispatch.json');write('Jump12H1SDKPreparation-20261203.json',prep)
print(json.dumps(dict(credited_models=8,distinct_Trains=13,closed_Trains=12,not_started=len(a['not_started_case_ids']),whole_plan_complete=False)))
