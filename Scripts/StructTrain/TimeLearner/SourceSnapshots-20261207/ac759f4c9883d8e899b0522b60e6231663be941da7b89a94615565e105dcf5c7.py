from pathlib import Path
import os,json,hashlib,datetime
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner'
def load(name):
 envelope=json.loads((T/name).read_bytes());assert envelope['rc']==0;return json.loads(envelope['stdout'])
def write(path,value):
 assert not path.exists(),path
 path.write_text(json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False)+'\n','utf-8')
v=load('tl-cycle-BranchRs-closed-balanced-short16-20261201-20261130.json');rows=[]
for r in v['cases']:
 assert len(r['timing']['trials'])==8
 rows.append(dict(case_id=r['case_id'],counts={k:r['counts'][k]for k in ['TP','FP','FN','TN']},condition_fingerprint=r['condition_fingerprint'],native_manifest=r['native_manifest'],model_revision=r['model_revision'],threshold=r['threshold'],sample_order=r['design']['sample_order'],target_position=r['design']['target_position']+1,target_predecessor=r['design']['target_predecessor'],reset_policy=r['design']['following_trial_reset_policy'],trials=r['timing']['trials'],source_training_outcome=r['source_training_outcome']))
assert len(rows)==16
for r in rows:
 assert r['counts']['TP']==1 and r['counts']['FN']==0
 if r['case_id'].startswith('reset-'):assert r['counts']['FP']==0 and r['counts']['TN']==7
assert sum(r['counts']['FP']>0 for r in rows if r['case_id'].startswith('preserve-'))==7
assert sum(any(t['label']=='target'and t['before_last_input_count']>0 for t in r['trials'])for r in rows)==2
write(D/'BranchRsBalancedShort16Complete-20261201.json',dict(kind='timelearner_BranchRs_complete_balanced_short16_timing',schema_version=1,UTC=v['UTC'],terminal=v['terminal'],declaration=v['declaration'],complete_cases=16,complete_observations=128,source_training_outcome=v['original_training_outcome'],new_Train=False,new_threshold_selection=False,new_Native_cases=v['new_Native_cases'],reused_completed_cases=v['reused_completed_cases'],all_referenced_manifests_unchanged=True,all_Native_groups_closed=True,step_between_onsets_seconds=.69,all_positions_and_directed_adjacent_pairs_balanced=True,higher_order_history_balanced=False,all_permutations_checked=False,primary_archive_and_independent_reader_and_figures_pending=True,cases=rows,full_mode_matrix_complete=False,scientific_verdict=None))
p=load('tl-cycle-Jump12-further-parallel-resource-proof-20261201-20261130.json');fleet=json.loads((T/'tl-fleet-further-parallel-20261201-a1.json').read_bytes())
proof={k:v for k,v in p.items()if k!='groups'};proof['live_groups']=sum(not x['closure']for x in p['groups']);proof['closed_groups']=sum(x['closure']for x in p['groups'])
write(D/'FurtherParallelism-20261201.json',dict(kind='timelearner_further_parallel_execution_evidence',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),fleet_before_balanced16_closed=fleet,jump12_after_balanced16_closed=proof,long7_metadata_admission_dispatch=load('tl-cycle-Jump12-long-balanced-parallel7-admission-20261201-dispatch-20261130.json'),long7_cohort_dispatch=load('tl-cycle-branch-rs-balanced-long16-parallel7-jump12-20261201-dispatch-20261130.json'),long7_request=json.loads((T/'branch-rs-balanced-long16-parallel7-jump12-20261201-controls/request.json').read_bytes()),long7_not_claimed_complete=True,closed_native_benchmark='ParallelConsoleBenchmark-20261201.json',memory_limits_sum_bytes=16*1024**3,existing_jobs_reconfigured=False,scientific_verdict=None))
gallery=load('tl-cycle-M40-Data2-independent-gallery-current-r3-20261201-20261130.json');selection=json.loads((T/'TimeLearner-Branch32-gallery-QA-20261201/sources.json').read_bytes());selection.pop('top_files',None)
selection['visually_reviewed_files']=[r['record']for r in selection['images']if Path(r['record']['path']).name in ['short-r4-preserve-4-positive-full.png','short-r4-preserve-4.png']and ((r['folder']=='soma-figures'and Path(r['record']['path']).name.endswith('positive-full.png'))or(r['folder']=='LT-figures'and not Path(r['record']['path']).name.endswith('positive-full.png')))]
selection['whole_gallery_visual_review_complete']=False
write(D/'BranchRsCadence32IndependentReader-20261201.json',dict(kind='timelearner_BranchRs32_independent_readback_and_selected_visual_review',schema_version=1,reader_and_renderer=gallery,selected_images=selection,full_mode_matrix_complete=False,scientific_verdict=None))
print('Saved compact balanced16, resource/admission and independent-reader receipts; no primary binary or image copied into Git.')
