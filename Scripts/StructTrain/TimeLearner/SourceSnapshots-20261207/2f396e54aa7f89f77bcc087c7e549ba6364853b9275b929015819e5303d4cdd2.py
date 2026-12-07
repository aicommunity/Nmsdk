from pathlib import Path
import sys,json,time,os,subprocess,traceback,copy
c=Path(sys.argv[1]);spec=json.loads((c/'queue-specification.json').read_bytes());b=Path(spec['execution_root']);source=Path(spec['source']);sys.path.insert(0,str(source));sys.dont_write_bytecode=True;o=Path(spec['queue_output'])
from Scripts.StructTrain.TimeLearner.owned_native_job import _identity,_same_process
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.runtime import file_record,snapshot,source_closure
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.prepared_count_training import matched_count_job
from Scripts.StructTrain.TimeLearner.linux_count_training import context,launch
def read(p):return json.loads(p.read_bytes())
def write(p,value):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')
def git(*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(c),*args],stderr=subprocess.PIPE).decode().strip()
controlled={p.name:file_record(p)for p in(c/'queue-specification.json',c/'queue-supervisor.py')}
def guard():
 assert all(file_record(c/n)==record for n,record in controlled.items())
 assert all(file_record(c/'input'/n)==record for n,record in spec['inputs'].items())
try:
 write(o/'owner.json',_identity());_source_snapshot(source,spec['tool_commit']);start=time.monotonic();SDK=b/'readbacks'/spec['SDK_job'];native=b/'readbacks'/spec['SDK_native_output'];write(o/'state.json',dict(state='waiting_for_full_native_SDK114',predecessor=str(SDK),training_started=False,scientific_verdict=None))
 while True:
  guard();assert time.monotonic()-start<spec['maximum_wait_seconds'],'SDK_wait_budget'
  assert not(o/'cancel.request').exists(),'cold_queue_cancelled'
  assert not(SDK/'exception.json').exists(),'predecessor_SDK_failed'
  if(SDK/'terminal.json').is_file():
   result=read(SDK/'terminal.json');assert result['execution']=='completed'and result['SDK_validated']and result['selected_tests']==114 and result['source_commit']==spec['tool_commit']
   if _same_process(read(SDK/'owner.json')):
    time.sleep(15);continue
   terminal=read(native/'terminal.json');assert terminal['built']and terminal['job_validation_passed']and terminal['cohort_assertions_passed'];assert terminal['expected_cpp_cases']==terminal['audited_completed_cpp_cases']==terminal['actual_audited_assertion_passed_cpp_cases']==114;assert not terminal['actual_audited_failed_cpp_ids']and not terminal['heartbeat_errors']and not terminal['final_capture_errors']
   if Reservations.open_existing(b/'resource-reservations.sqlite3').inspect()['reserved']['slots']==0:break
  time.sleep(15)
 guard();_source_snapshot(source,spec['tool_commit']);assert source_closure(source)['Libraries/Nmsdk-PulseLib']['head']=='3f5a2205a4e6c02de545cdc214172482ac53c4b2'
 runtime=b/spec['SDK_runtime'];manifest=snapshot(source,runtime/'NeuroModelerConsole',runtime/'NeuroModelerConsole.ini',b/spec['SDK_build']/'CMakeCache.txt');write(c/'runtime.json',manifest)
 original=read(c/'input/original-job.json');prior=read(c/'input/before-count-job.json');candidate=matched_count_job(original,spec['run_id'],maximum_synapses=128)
 def without_attempt(job):
  result=copy.deepcopy(job);result.pop('sha256',None);result['configuration'].pop('run_id',None);return result
 assert without_attempt(candidate)==without_attempt(prior),'scientific_case_or_budget_changed'
 config=candidate['configuration'];assert config['maximum_wall_seconds']==32400 and config['search']['maximum_probes']==160 and config['search']['maximum_sweeps']==1 and config['model']['normalization']=='N0'
 template=read(c/'input/template-request.json');request={**template,'job_id':spec['job_id'],'worker_host':'Elder-1','execution_root':str(b),'tool_commit':spec['tool_commit'],'sdk_source':str(source),'run_id':spec['run_id'],'original_job':file_record(c/'input/original-job.json'),'original_initial_state':file_record(c/'input/original-initial-state.json'),'runtime':file_record(c/'runtime.json')};write(c/'request.json',request)
 before_manifest=read(c/'input/before-runtime.json');same_compiler=manifest['compiler']['sha256']==before_manifest['compiler']['sha256'];flags=('CMAKE_BUILD_TYPE','CMAKE_CXX_FLAGS','CMAKE_CXX_FLAGS_RELEASE','RDK_USE_LLM','RDK_LLM_BUILD_EMBEDDED');flag_comparison={k:dict(before=before_manifest['build_flags'].get(k),after=manifest['build_flags'].get(k))for k in flags}
 write(c/'same-case-and-SDK-binding.json',dict(comparison_host='Elder-1 both before and after',same_compiler_executable_bytes=same_compiler,compiler_flags=flag_comparison,old_runtime=file_record(c/'input/before-runtime.json'),original_before_job=file_record(c/'input/before-count-job.json'),SDK_terminal=file_record(SDK/'terminal.json'),native_SDK_terminal=file_record(native/'terminal.json'),cold_case_identical_except_attempt_run_id=True,physical_preflights_and_Ns2_positive_control_still_required=True,search_probes=160,maximum_sweeps=1,search_wall_seconds=32400,scientific_verdict=None))
 plan=context(c/'request.json');assert plan['sdk']==source and plan['job']==candidate
 git('add','-f','runtime.json','request.json','same-case-and-SDK-binding.json');git('commit','-qm','Bind accepted SDK and identical cold Classic case before proposal-order experiment')
 from Scripts.StructTrain.TimeLearner.external_archive import _root,store
 archive=_root('/mnt/nmsdk-structtrain-archive');pack=c/'ready-controls.bundle';git('bundle','create',str(pack),'--all');backup=store(pack,archive);write(o/'ready-controls.json',dict(commit=git('rev-parse','HEAD'),bundle=backup,scientific_verdict=None))
 dispatch=launch(c/'request.json');write(c/'training-dispatch.json',dispatch);write(o/'terminal.json',dict(execution='dispatched',training_dispatch=dispatch,cold=True,search_and_time_budget_unchanged=True,training_outcome_not_yet_known=True,scientific_verdict=None))
except BaseException as error:
 write(o/'exception.json',dict(reason=str(error),traceback=traceback.format_exc(),restart_performed=False,scientific_verdict=None));raise
