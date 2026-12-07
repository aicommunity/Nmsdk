from pathlib import Path
import datetime,json,os,subprocess,sys,time,traceback
c=Path(sys.argv[1]);spec=json.loads((c/'queue-specification.json').read_bytes());b=c.parents[1];source=Path(spec['source']);sdk=Path(spec['sdk_source']);out=Path(spec['queue_output']);sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.owned_native_job import _identity,_same_process,status
from Scripts.StructTrain.TimeLearner.runtime import file_record,snapshot,source_closure
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.prepared_count_training import matched_count_job
from Scripts.StructTrain.TimeLearner.n0_length_policy import declare_n0_length_job
from Scripts.StructTrain.TimeLearner.linux_count_training import context,launch
from Scripts.StructTrain.TimeLearner.external_archive import _root,store
def read(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def git(*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(c),*args],stderr=subprocess.PIPE,timeout=60).decode().strip()
guards={p.name:file_record(p)for p in [c/'queue-specification.json',c/'queue-supervisor.py']}
def guard():
 assert all(file_record(c/n)==r for n,r in guards.items())
 assert all(file_record(c/'input'/n)==r for n,r in spec['inputs'].items())
try:
 write(out/'owner.json',_identity());begun=time.monotonic();SDK=b/'readbacks'/spec['SDK_job'];native=b/'readbacks'/spec['SDK_output'];codecs=b/'readbacks'/spec['codecs_job'];registry=Reservations.open_existing(b/'resource-reservations.sqlite3')
 write(out/'waiting.json',dict(state='waiting_for_SDK114_and_actual_two_N0_codecs',SDK=str(SDK),codecs=str(codecs),training_started=False,scientific_verdict=None))
 while True:
  guard();assert not(out/'cancel.request').exists(),'policy4_queue_cancelled';assert time.monotonic()-begun<spec['maximum_wait_seconds'],'policy4_queue_observation_budget_exhausted_without_restart'
  assert not(SDK/'exception.json').exists(),'predecessor_SDK_failed';assert not(codecs/'exception.json').exists(),'predecessor_actual_N0_codecs_failed'
  if(SDK/'terminal.json').is_file()and(codecs/'terminal.json').is_file():
   accepted=read(SDK/'terminal.json');ct=read(codecs/'terminal.json');assert accepted['execution']=='completed'and accepted['SDK_validated']and accepted['selected_tests']==114
   assert ct['execution']=='completed'and ct['actual_native_tests_passed']==2 and ct['all_processes_closed']
   state=status(b/'readbacks'/(spec['SDK_output']+'-controller'))
   if not _same_process(read(SDK/'owner.json'))and not _same_process(read(codecs/'owner.json'))and not state['supervisor_live']:
    assert state['outer']['all_processes_closed']and state['result']['outer_closed']
    if registry.inspect()['reserved']['slots']==0:break
  time.sleep(15)
 guard();_source_snapshot(source,spec['tool_commit']);closure=source_closure(sdk);assert closure['root']['head']=='49c4f08cc4cbc4675ce3e6dba160b931ab18d556'and closure['Libraries/Nmsdk-PulseLib']['head']=='f52713ce3d807c9a0abd8655caff82daba400519'
 archive=_root('/mnt/nmsdk-structtrain-archive');proof=read(archive/'experiments/2026-11-24/N0-session-allowance-controls-ay19.json');assert proof['result']['root']==spec['tool_commit']and proof['result']['inventory']['observed']==160 and proof['result']['inventory']['assertion_status']=='passed'and proof['result']['Python_returncode']==0
 runtime=b/spec['SDK_runtime'];manifest=snapshot(sdk,runtime/'NeuroModelerConsole',runtime/'NeuroModelerConsole.ini',b/spec['SDK_build']/'CMakeCache.txt');write(c/'runtime.json',manifest)
 original=read(c/'input/original-job.json');job=declare_n0_length_job(matched_count_job(original,spec['run_id'],maximum_synapses=128),spec['run_id'],spec['maximum_n0_length_proposals']);assert job==read(c/'input/declared-policy4.json')
 template=read(c/'input/template-request.json');request={**template,'schema_version':2,'maximum_n0_length_proposals':4,'job_id':spec['job_id'],'worker_host':'Elder-1','execution_root':str(b),'tool_commit':spec['tool_commit'],'sdk_source':str(sdk),'run_id':spec['run_id'],'original_job':file_record(c/'input/original-job.json'),'original_initial_state':file_record(c/'input/original-initial-state.json'),'runtime':file_record(c/'runtime.json')};write(c/'request.json',request)
 plan=context(c/'request.json');assert plan['sdk']==sdk and plan['job']==job
 write(c/'same-physics-and-budget-binding.json',dict(compared_policy0=file_record(c/'input/declared-policy0.json'),compared_policy4=file_record(c/'input/declared-policy4.json'),SDK_terminal=file_record(SDK/'terminal.json'),native_codecs_terminal=file_record(codecs/'terminal.json'),production_controls_catalog='experiments/2026-11-24/N0-session-allowance-controls-ay19.json',unchanged_physics_objectives_tolerances_and_budgets=True,physical_cold_and_Ns2_preflights_still_required=True,search_probes=160,search_wall_seconds=32400,scientific_verdict=None))
 git('add','-f','runtime.json','request.json','same-physics-and-budget-binding.json');git('commit','-qm','Bind accepted SDK and actual native codecs before N0 policy4 cold Train');git('bundle','create',str(c/'ready-controls.bundle'),'--all');backup=store(c/'ready-controls.bundle',archive);write(out/'ready-controls.json',dict(commit=git('rev-parse','HEAD'),bundle=backup,scientific_verdict=None))
 dispatch=launch(c/'request.json');write(out/'training-dispatch.json',dispatch);write(out/'terminal.json',dict(execution='dispatched',training_dispatch=dispatch,cold=True,declared_policy=4,all_search_and_time_budgets_unchanged=True,training_outcome_not_yet_known=True,scientific_verdict=None))
except BaseException as e:
 write(out/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),restart_performed=False,scientific_verdict=None));raise
