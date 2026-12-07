from pathlib import Path
import sys,os,ast,json,hashlib,copy
T=Path(os.environ['TEMP']).resolve();short=json.loads((T/'tl-M40-runtime5-parallel4-dispatch-20261202.json').read_bytes());binding=json.loads((T/'tl-balanced-short-for-long-admission-20261202.json').read_bytes());job='classic-rs-balanced-long16-parallel4-refresh-m40-20261202';D=T/(job+'-controls');D.mkdir();q=copy.deepcopy(short['request'])
for key in ['bootstrap_actor','bootstrap_disk_bytes','policy_acceptance_sha256']:q.pop(key,None)
q.update(job_id=job,unit='timelearner-'+job,cadence='long',after_study=dict(request=binding['request'],owner=binding['owner'],terminal=None,source_unit=short['request']['unit']+'.service',source_invocation_id='0fccf81170fc4dbd8313645aa9269aff',declaration=binding['declaration'],controls_commit=binding['controls_commit']))
worker='''from pathlib import Path
import sys,os,json,subprocess
sys.dont_write_bytecode=True
request=Path(sys.argv[1]).resolve(strict=True);C=request.parent;q=json.loads(request.read_bytes());sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.linux_parallel_frozen_orders import main

def require(v,why):
 if not v:raise ValueError(why)
if len(sys.argv)==2:
 a=q['after_study']
 for k in ['request','owner','terminal','declaration']:require(file_record(Path(a[k]['path']))==a[k],'long_pair_short_binding_changed:'+k)
 old=json.loads(Path(a['request']['path']).read_bytes());owner=json.loads(Path(a['owner']['path']).read_bytes());terminal=json.loads(Path(a['terminal']['path']).read_bytes())
 require(old['schema_version']==5 and old['cadence']=='short'and old['actor_commit']==q['actor_commit']and old['runtime']==q['runtime']and old['model']==q['model']and old['model_revision']==q['model_revision']and old['threshold']==q['threshold']and old['source_manifest']==q['source_manifest'],'long_pair_matched_short_source_required')
 require(terminal['execution']=='completed'and terminal['validity']=='valid'and terminal['completed_cases']==16 and len(terminal['cases'])==16,'long_pair_complete_short16_required')
 expected={p+'-'+str(i)for p in ['reset','preserve']for i in range(8)};require({r['case_id']for r in terminal['cases']}==expected,'long_pair_short_case_set_changed')
 source=Path(old['output_root'])/old['job_id']
 for row in terminal['cases']:
  manifest=Path(row['native_manifest']['path']);require(file_record(manifest)==row['native_manifest']and row['model_revision']==q['model_revision']and row['threshold']==q['threshold'],'long_pair_short_manifest_changed');p=source/row['case_id'];require(inspect(p/'controller/contained')['all_processes_closed']and inspect(p/'run/process/contained')['all_processes_closed'],'long_pair_short_child_group_still_live')
 state=dict(x.split('=',1)for x in subprocess.check_output(['systemctl','--user','show',a['source_unit'],'-p','MainPID','-p','InvocationID'],text=True).splitlines());require(state['MainPID']=='0'and state['InvocationID']in('',a['source_invocation_id']),'long_pair_short_parent_still_live_or_reused')
 try:
  f=Path('/proc',str(owner['pid']),'stat').read_text().rsplit(') ',1)[1].split();live=f[19]==owner['start_ticks']and f[0]not in('Z','X')
 except(FileNotFoundError,ProcessLookupError):live=False
 require(not live,'long_pair_short_owner_still_live')
 require(subprocess.check_output(['git','-C',str(Path(a['request']['path']).parent),'rev-parse','HEAD'],text=True).strip()==a['controls_commit'],'long_pair_short_control_commit_changed')
 with(C/'accepted-short-study.json').open('x')as f:json.dump(dict(source=a,all16_manifests_verified=True,all_source_groups_closed=True,new_Train=False),f,indent=2)
main([str(request),*sys.argv[2:]])
'''
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf8');q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest();(D/'request-draft.json').write_text(json.dumps(q,indent=2),'utf8')
v=dict(kind='timelearner_prepared_matched_long16_not_dispatched',schema_version=1,request=q,controls=str(D),source_short_completed_cases=binding['progress.json']['completed_cases'],dispatch_requires_exact_closed_short16_terminal=True,Native_started=False,case_conditions=16,planned_concurrency=4,model_or_threshold_changed=False)
(T/'tl-M40-balanced-long16-prepared-20261202.json').write_text(json.dumps(v,indent=2),'utf8');print(json.dumps({k:v[k]for k in v if k not in ['request']},ensure_ascii=False))
