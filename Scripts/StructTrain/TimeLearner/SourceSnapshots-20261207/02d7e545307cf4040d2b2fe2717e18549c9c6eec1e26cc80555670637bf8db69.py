from pathlib import Path
import hashlib, json, os, shutil, subprocess, sys, time, traceback
sys.dont_write_bytecode=True
c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes())
out=Path(q['orchestration_output']);out.mkdir()
log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record, source_closure, loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def git(*a):return subprocess.check_output(['git','-C',str(c),*a],stderr=subprocess.STDOUT)
def alive(v):
 try:
  s=Path('/proc',str(v['pid']),'stat').read_text().rsplit(')',1)[1].split()
  return s[19]==str(v['start_ticks']) and s[0] not in ('Z','X') and Path('/proc/sys/kernel/random/boot_id').read_text().strip()==v['boot_id']
 except FileNotFoundError:return False
lease=registry=None
def reserve(label):
 global lease
 assert lease is None and shutil.disk_usage(out).free>=24*1024**3,'declared_Data_disk_admission'
 lease=registry.reserve(q['job_id']+'-'+label,[dict(path=str(p),access=a)for p,a in [(Path(q['actor']),'read'),(Path(q['source_train']),'read'),(Path(q['sdk']),'read'),(c,'write'),(out,'write'),(Path(q['inputs']),'write')]],ttl_seconds=7800,demands=dict(slots=1,memory_bytes=16*1024**3,disk_bytes=8*1024**3))
 write(out/(label+'-reservation.json'),lease)
def release(label):
 global lease
 registry.release(lease['token'],note=label+' separate Python process closed; native owns its separate reservation');lease=None
def python(label,args,seconds):
 command=[sys.executable,'-B',*args]
 write(out/(label+'-started.json'),dict(command=command,maximum_wall_seconds=seconds))
 with(out/(label+'-stdout.log')).open('xb')as stdout,(out/(label+'-stderr.log')).open('xb')as stderr:
  r=subprocess.run(command,cwd=q['actor'],stdout=stdout,stderr=stderr,timeout=seconds)
 write(out/(label+'-closed.json'),dict(returncode=r.returncode,child_closed=True))
 assert r.returncode==0,label+'_failed'
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 receiver=Path(q['source_receiver'])
 while not(receiver/'terminal.json').exists():
  assert not(receiver/'failure.json').exists(),'source_receiver_failed'
  assert alive(load(receiver/'owner.json')),'source_receiver_closed_without_success'
  time.sleep(2)
 assert load(receiver/'terminal.json')['validity']=='valid'
 before=_source_snapshot(Path(q['actor']),q['actor_commit']);write(out/'source-before.json',before)
 source=Path(q['source_train']);terminal=load(source/'terminal.json')
 assert terminal['execution']=='completed' and terminal['validity']=='valid' and terminal['training_outcome']=='budget_exhausted' and terminal['model_revision']==q['source_model_revision']
 assert not alive(load(source/'owner.json')),'original_Train_parent_still_live'
 for phase in ['preflight','factor-preflight','train']:assert inspect(source/phase/'process/contained')['all_processes_closed']
 runtime=load(c/'runtime.json');assert runtime['runtime_fingerprint']==q['native_runtime_fingerprint'] and source_closure(Path(q['sdk']))==runtime['source_closure']
 original=source/'train';manifest=load(original/'run-manifest.json')
 assert manifest['analysis']['completed_boundary']is False and manifest['analysis']['training_outcome']=='budget_exhausted'
 package=original/'native/train_stopped_state.json'
 assert file_record(package)==q['source_package']
 frozen={str(p):file_record(p)for p in [c/'request.json',c/'runtime.json',c/'matrix-template.json',original/'run-manifest.json',original/'native/execution.json']}
 write(out/'frozen-inputs.json',frozen)
 registry=Reservations.open_existing(Path(q['registry']));assert registry.inspect()['reserved']['slots']==0
 reserve('prepare')
 write(c/'source-audit.json',manifest['analysis']['training_audit'])
 prepared=c/'prepared';prepared.mkdir()
 declaration=dict(kind='timelearner_stopped_baseline_preparation',schema_version=2,source_native=str(original/'native'),source_proof=str(original/'run-manifest.json'),source_audit=str(c/'source-audit.json'),template_envelope=str(c/'matrix-template.json'),native_runtime=str(c/'runtime.json'),sdk_source=q['sdk'],destination=str(prepared),inputs=q['inputs'],output=q['native_output'],run_id=q['run_id'],python_source=q['actor'])
 write(c/'declaration.json',declaration)
 python('prepare',['-m','Scripts.StructTrain.TimeLearner.prepare_stopped_baseline',str(c/'declaration.json')],7200)
 proposal=load(prepared/'proposal.json');assert proposal['trials']==8 and proposal['original_outcome']=='budget_exhausted' and proposal['source_model_revision']==q['source_model_revision']
 spec_path=prepared/'specification.json';spec=load(spec_path);write(c/'original-prepared-specification.json',spec)
 spec.update(memory_bytes=q['native_memory_bytes'],maximum_wall_seconds=q['native_wall_seconds'],disk=q['disk']);spec_path.write_bytes((json.dumps(spec,indent=2,allow_nan=False)+'\n').encode())
 git('add','source-audit.json','declaration.json','prepared','original-prepared-specification.json');git('commit','-m','Freeze full audited Classic cap24 source and eight actual diagnostic trials; preserve stopped Train outcome')
 for name in git('ls-tree','-r','--name-only','HEAD').decode().splitlines():assert(c/name).read_bytes()==git('show','HEAD:'+name)
 write(out/'prepared-controls.json',dict(commit=git('rev-parse','HEAD').decode().strip(),specification=file_record(spec_path),new_Train=False))
 release('prepare')
 python('native',[str(prepared/'worker.py'),'--controls',str(prepared)],q['native_wall_seconds']+300)
 native=Path(q['native_output']);assert load(native/'terminal.json')['native_process_completed'] and inspect(native/'process/contained')['all_processes_closed']
 reserve('audit');python('audit',['-m','Scripts.StructTrain.TimeLearner.audit_prepared_diagnostic','--controls',str(prepared),'--output',str(out/'independent-audit.json')],7200);release('audit')
 audit=load(out/'independent-audit.json');assert audit['complete_source_history_audited'] and audit['training_completed']is False
 assert {p:file_record(Path(p))for p in frozen}==frozen and file_record(package)==q['source_package']
 assert _source_snapshot(Path(q['actor']),q['actor_commit'])==before and source_closure(Path(q['sdk']))==runtime['source_closure'];write(out/'source-after.json',before)
 loaded=loaded_process_files(os.getpid(),Path(sys.executable));write(out/'reader-loaded-files.json',loaded)
 folder=out/'actual-reader-loaded-bytes';folder.mkdir()
 for r in loaded:
  p=Path(r['path']);assert file_record(p)==r;target=folder/r['sha256']
  if not target.exists():shutil.copyfile(p,target)
  record=file_record(target);assert(record['size'],record['sha256'])==(r['size'],r['sha256'])
 write(out/'terminal.json',dict(execution='completed',validity='valid',counts=audit['native_evidence']['metrics']['pooled_counts'],observations=8,full_evaluation_audit_complete=True,source_model_revision=audit['source_model_revision'],runtime_fingerprint=runtime['runtime_fingerprint'],training_completed=False,diagnostic_only=True,initial_threshold_unchanged=True,calibration_not_performed=True,temporal_figures_pending=True,full_archival_pending=True,new_Train=False,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
finally:
 if lease is not None:release('failed-Python-phase')
