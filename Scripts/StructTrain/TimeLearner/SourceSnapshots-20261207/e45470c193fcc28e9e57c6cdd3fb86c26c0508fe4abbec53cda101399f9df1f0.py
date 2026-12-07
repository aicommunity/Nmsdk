from pathlib import Path
import sys,os,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,control_dispatch
r=remote('short16-terminal-for-long','17',"""from pathlib import Path
import sys,json,subprocess,shutil,datetime
B=Path('/media/user/Data/TimeLearnerRefactor');j='classic-rs-balanced-short16-parallel4-refresh-m40-20261202';M=B/'readbacks'/j;C=B/'requests'/j;sys.dont_write_bytecode=True;sys.path.insert(0,str(B/'operators/parallel-runtime-transition-adadefa6c125-20261202'))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
v=json.loads((M/'terminal.json').read_bytes());assert v['completed_cases']==16 and v['execution']=='completed'
r=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),terminal=file_record(M/'terminal.json'),rows=[dict(case_id=x['case_id'],counts={k:x['counts'][k]for k in ['TP','FP','FN','TN']},target_early=x['timing']['target_trials_with_before_last_output'],target_late=x['timing']['target_trials_with_at_or_after_last_output'])for x in v['cases']],Main_reserved=Reservations.open_existing(B/'resource-reservations.sqlite3').inspect()['reserved'],OS_free_bytes=shutil.disk_usage('/home/user/TimeLearnerCadenceOutputs').free)
assert r['Main_reserved']['slots']==0;r['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState'],text=True);assert 'MainPID=0'in r['unit'];print(json.dumps(r))""")
(T/'tl-ClassicRs-short16-final-binding-20261202.json').write_text(json.dumps(r,indent=2),'utf8')
prepared=json.loads((T/'tl-M40-balanced-long16-prepared-20261202.json').read_bytes());D=Path(prepared['controls']);q=json.loads((D/'request-draft.json').read_bytes());q['after_study']['terminal']=r['terminal'];(D/'request.json').write_text(json.dumps(q,indent=2),'utf8');v=dict(request=q,launch=control_dispatch('17',q['base'],q['job_id'],D,memory=q['controller_memory_bytes'],wall=176400));(T/'tl-M40-balanced-long16-dispatch-20261202.json').write_text(json.dumps(v,indent=2),'utf8');print(json.dumps(dict(short16=r,long_launch=v['launch']),ensure_ascii=False))
