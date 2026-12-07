from pathlib import Path
import json,datetime
D=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner');now=datetime.datetime.now(datetime.timezone.utc).isoformat()
def rw(n,change):
 p=D/n;r=json.loads(p.read_bytes());change(r);r['UTC']=now;p.write_text(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
def profiles(r):
 for row in r['cases']:
  if row['topology']=='Branch'and row['normalization']=='Ns':row.update(independent_primary_reader='completed: all3895 primary members and48 observations across two profiles',figures='96Soma/LT figure sets,542external cache files;10selectedPNG visually checked; source BranchNsProfilePairSelectedVisualQA-20261203.json')
rw('ScientificProfilePairsEvidenceCredit-20261203.json',profiles)
def progress(r):
 r['scientific_jobs']['Jump12']['execution']='source oom-kill preserved; actual confirmation8 complete1TP/1FP/0FN/6TN; separate frozenTest8 running'
 r['current_verified_additions_20261203']['BranchNs_profile48_complete']='BranchNsProfilePairFullPrimary-20261203.json'
 r['current_verified_additions_20261203']['BranchNs_profile_selected10_visual_QA']='BranchNsProfilePairSelectedVisualQA-20261203.json'
 r['current_verified_additions_20261203']['Windows_single_actual_recognition']='WindowsSingleStateRecognitionAcceptance-20261203.json'
 r['current_structural_inhibition_progress']='StructuralInhibitionScientificProgress-20261203.json'
 r['whole_plan_complete']=False
rw('AcceptedCompletionOrderProgress-20261202.json',progress)
