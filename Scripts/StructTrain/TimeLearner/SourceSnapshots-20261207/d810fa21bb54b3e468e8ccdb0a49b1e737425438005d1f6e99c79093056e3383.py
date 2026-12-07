from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path[:0]=[str(T),str(R)];from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import sys,json,datetime,subprocess
B=Path('/home/user/Nmsdk-experiments');J='branch-rs-balanced-long16-parallel7-jump12-20261201';O=B/'readbacks'/J;C=B/'requests'/J;sys.path.insert(0,str(B/'operators/frozen-cadence-91d2b4f25720-20261201'))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
terminal=O/'terminal.json';v=json.loads(terminal.read_bytes());require=lambda x:None if x else (_ for _ in()).throw(ValueError('closed_long16_evidence_mismatch'))
require(v['execution']=='completed'and v['validity']=='valid'and v['completed_cases']==16 and v['observations']==128)
short_decl=B/'readbacks/branch-rs-balanced-short16-parallel4-jump12-20261201-r2/declaration.json'
require(file_record(short_decl)['sha256']=='b70256dff8a1f0e117ca06c6610bf1d72704a7b6818f8ecce7abee572e6c0564')
short=json.loads(short_decl.read_bytes())
rows=[]
for row in v['cases']:
 mf=Path(row['native_manifest']['path']);require(file_record(mf)==row['native_manifest']);m=json.loads(mf.read_bytes());require(m['execution']=='completed'and m['validity']=='valid'and m['analysis']['frozen_model_verified'])
 metrics=m['analysis']['metrics'];require(metrics['model_revision']==row['model_revision']and metrics['effective_threshold']==row['threshold']and {k:metrics['pooled_counts'][k]for k in['TP','FP','FN','TN']}=={k:row['counts'][k]for k in['TP','FP','FN','TN']})
 require(inspect(mf.parent/'process/contained')['all_processes_closed']and inspect(O/row['case_id']/'controller/contained')['all_processes_closed'])
 old_design=short['cases'][row['case_id']]['design']
 for key in ['source_pattern_hashes','sample_order','target_position','target_predecessor','protocol_id','frequency_hz','first_trial_reset_policy','following_trial_reset_policy']:
  require(row['design'][key]==old_design[key])
 rows.append(row)
archive='Jump12-BranchRs-balanced-short16-Data2-full-primary-20261201';AO=B/'readbacks'/archive
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),terminal=file_record(terminal),request=file_record(C/'request.json'),control_commit=subprocess.check_output(['git','-C',str(C),'rev-parse','HEAD'],text=True).strip(),cases=rows,closed_groups=32,original_training_outcome=v['original_training_outcome'],new_Train=False,new_threshold_selection=False,independent_reader_and_primary_archive_pending=True,short_declared_pattern_hashes_and_protocol_match=True,short_declaration=file_record(short_decl),short_archive_terminal=dict(record=file_record(AO/'terminal.json'),value=json.loads((AO/'terminal.json').read_bytes())),scientific_verdict=None)))
'''
v=remote('closed-balanced-long16-current-20261202','12',s,timeout=60)
(T/'tl-closed-balanced-long16-current-20261202.json').write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
rows=[]
for r in v['cases']:
 t=next(t for t in r['timing']['trials']if t['label']=='target')
 rows.append(dict(case_id=r['case_id'],counts={k:r['counts'][k]for k in ['TP','FP','FN','TN']},target_before_last=t['before_last_input_count'],target_delays=t['spike_times_from_last_input']))
print(json.dumps(dict(closed_cases=len(rows),cases=rows,short_archive=v['short_archive_terminal']),ensure_ascii=False))
