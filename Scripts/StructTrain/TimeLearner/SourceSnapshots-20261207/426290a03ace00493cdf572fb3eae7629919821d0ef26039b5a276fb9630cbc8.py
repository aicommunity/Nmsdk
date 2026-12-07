from pathlib import Path
import sys,json,copy,runpy
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());sys.dont_write_bytecode=True;sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
A=Path(q['source_admission_output']);assert not A.exists();A.mkdir()
pool=Reservations.open_existing(Path(q['base'])/'resource-reservations.sqlite3')
lease=pool.reserve(q['job_id']+'-source-admission',[dict(path=str(C),access='read'),dict(path=str(A),access='write')],ttl_seconds=600,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=1024**2))
try:
 module=runpy.run_path(str(C/'controller.py'))
 assert module['phase_wall_budget'](q)==3600
 default=dict(q);default.pop('maximum_phase_wall_seconds');assert module['phase_wall_budget'](default)==2160
 budget_checks={}
 for name,value,reason in [('boolean',True,'matched_evaluation_phase_wall_budget'),('zero',0,'matched_evaluation_phase_wall_budget'),('oversized',7201,'matched_evaluation_phase_wall_budget'),('insufficient_controller',3600,'matched_evaluation_phase_wall_exceeds_controller_budget')]:
  bad=dict(q);bad['maximum_phase_wall_seconds']=value
  if name=='insufficient_controller':bad['maximum_wall_seconds']=7200
  try:module['phase_wall_budget'](bad)
  except ValueError as error:
   assert str(error)==reason,(name,str(error));budget_checks[name]=reason
  else:raise AssertionError('invalid phase wall admitted:'+name)
 write_json_record(A/'phase-wall-admission.json',dict(execution='completed',explicit_phase_wall_seconds=3600,legacy_default=2160,negative_checks=budget_checks,new_Native_calls=0),output_root=A)
 from Scripts.StructTrain.TimeLearner.contained_process import inspect
 previous=Path('/home/user/TimeLearnerCadenceOutputs/Jump12-final-BranchNs-SymInh-DATA4-frozen8-20261204-r1/baseline/process/contained');assert inspect(previous)['all_processes_closed']is True
 actual=module['evaluation_source'](q);assert actual[-1]['full_history_audit_bound'] is True
 checks={}
 for name,reason in [('wrong_model_revision','matched_evaluation_DATA4_history_or_model_changed'),('wrong_source_sha256','matched_evaluation_DATA4_source_bytes_changed')]:
  bad=copy.deepcopy(q)
  if name=='wrong_model_revision':bad['source_model_revision']='0'*64
  else:bad['source']['physical_DATA']['sha256']='0'*64
  try:module['evaluation_source'](bad)
  except ValueError as error:
   assert str(error)==reason,(name,str(error));checks[name]=str(error)
  else:raise AssertionError('invalid source admitted: '+name)
 write_json_record(A/'source-admission.json',dict(execution='completed',actual_source_bound=True,negative_checks=checks,new_Native_calls=0,new_Train=False),output_root=A)
finally:pool.release(lease['token'],note='DATA4 source admission closed before native evaluation')
module['run'](str(C/'request.json'))
