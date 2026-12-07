from pathlib import Path
import json,sys
c=Path(sys.argv[1]);d=json.loads((c/'launch.json').read_bytes());sdk=Path(d['sdk']);b=Path(d['base']);sys.path.insert(0,str(sdk));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.contained_runner import execute
from Scripts.StructTrain.TimeLearner.runtime import file_record,applied_loader_environment,source_closure
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.native_characterization import audit_execution as audit_probe
from Scripts.StructTrain.TimeLearner.probe_reports import _read_probe_data
from Scripts.StructTrain.TimeLearner.trial_response_comparison import _delta
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
def read(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
assert all(file_record(Path(r['path']))==r for r in d['inputs'])
out=Path(d['output']);out.mkdir();runtime=read(c/'runtime.json');old=read(c/'baseline-runtime.json');baseline=read(c/'input/original-initial-state.json')
assert source_closure(sdk)==runtime['source_closure'] and source_closure(Path(d['baseline_sdk']))==old['source_closure']
def run(r,mode,job,dest):
 dest.mkdir()
 with applied_loader_environment(r):
  p=execute(r,['--app-ini',r['app_ini']['path'],'--timelearner-'+mode,str(job),'--timelearner-output',str(dest/'native')],Path(r['executable']['path']).parent,dest/'process',900,memory_bytes=4*1024**3,tasks=64,cooperative_capture=True)
 write(dest/'process-result.json',p)
 assert p['execution']=='completed' and p['all_processes_closed'] and p['runtime_provenance']=='loaded_files_captured'
 initial=read(dest/'native/initial-state.json')
 if mode=='preflight':write(dest/'audit.json',audit_execution('preflight',dest/'native',read(job)))
 else:write(dest/'audit.json',audit_probe(dest/'native'))
 return initial
initial=run(runtime,'preflight',c/'job.json',out/'initial-preflight')
assert initial['identity']==baseline['identity'] and initial['parameters']==baseline['parameters']
factor=run(runtime,'preflight',c/'factor-job.json',out/'factor-preflight')
assert factor['parameters'][0]['synapses']==2 and len(factor['identity']['model']['nodes'])>len(initial['identity']['model']['nodes'])
comparisons=[]
for i in range(4):
 pairs=[]
 for label,r in [('old',old),('new',runtime)]:
  dest=out/('reference-'+str(i)+'-'+label);state=run(r,'probe',c/'references'/('input-'+str(i)+'.json'),dest)
  assert state['identity']==baseline['identity'] and state['parameters']==baseline['parameters']
  trace=dest/'native/probe_trial_1.csv';packet,_,observation,_,_,samples,_,quality=_read_probe_data(dest/'native/probe_trial_1.json',trace,allow_incomplete=True)
  assert observation['complete'] and quality['recorded_window_complete'] and samples
  pairs.append((packet,samples,file_record(trace)))
 (a,left,lr),(z,right,rr)=pairs
 difference=_delta([[s['time'],s['stimulus'],*s['soma']]for s in left],[[s['time'],s['stimulus'],*s['soma']]for s in right])
 assert difference is not None and difference<=1e-12 and a['observation']['stimuli']==z['observation']['stimuli'] and len(a['observation']['stimuli'])==4
 comparisons.append(dict(input_index=i,old_trace=lr,new_trace=rr,samples=len(left),maximum_absolute_sample_difference=difference,actual_stimuli_preserved=True))
assert all(file_record(Path(r['path']))==r for r in d['inputs'])
_source_snapshot(sdk,d['head']);assert source_closure(sdk)==runtime['source_closure'] and source_closure(Path(d['baseline_sdk']))==old['source_closure']
write(out/'terminal.json',dict(execution='completed',validity='valid',initial_nodes=len(initial['identity']['model']['nodes']),factor_nodes=len(factor['identity']['model']['nodes']),initial_model_revision=initial['identity']['sha256'],initial_reference_comparisons=comparisons,training_reference_not_replaced=True,mathematical_case_and_budget_unchanged=True,scientific_verdict=None))
