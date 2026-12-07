from pathlib import Path
import sys,os,json,datetime,traceback,ctypes
sys.dont_write_bytecode=True;b=Path('D:/Projects/TimeLearnerWorker');c=b/'controls/branch-fourth-intervention-launch-fp46';actor=b/'source-native-closing-admission-fp12';log=(c/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log

def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write(chr(10));f.flush();os.fsync(f.fileno())
try:
 api=ctypes.WinDLL('kernel32',use_last_error=True);api.GetCurrentProcess.restype=ctypes.c_void_p;api.GetProcessTimes.argtypes=[ctypes.c_void_p]+[ctypes.POINTER(ctypes.c_ulonglong)]*4;times=[ctypes.c_ulonglong()for _ in range(4)];assert api.GetProcessTimes(api.GetCurrentProcess(),*[ctypes.byref(x)for x in times]);write(c/'owner.json',dict(pid=os.getpid(),creation_filetime=str(times[0].value),executable=sys.executable));sys.path.insert(0,str(actor));from Scripts.StructTrain.TimeLearner import prepared_physical_study as study
 from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison
 admission=json.loads((c/'reference-admission.json').read_bytes());assert admission['all16_full_responses_preserved']and admission['compared_full_observations']==16;reference=json.loads((b/'controls/branch-fourth-reference-launch-fp28/terminal.json').read_bytes());assert reference['all16_full_responses_preserved'];old=b/'jobs/branch-r3-historical-reference-fp24/restored';results=[]
 for tick in (560,640,720):
  for suffix in ('reset','preserve'):
   run='branch-fourth-t'+str(tick)+'-'+suffix+'-win8-fp27';controls=b/'controls'/run;output=b/'jobs'/run;assert not output.exists();write(c/(str(tick)+'-'+suffix+'-started.json'),dict(controls=str(controls),utc=datetime.datetime.now(datetime.timezone.utc).isoformat()));study.run(controls);terminal=json.loads((output/'terminal.json').read_bytes());model=json.loads((b/'jobs'/(run+'-inputs')/'model.json').read_bytes());comparisons=[]
   with trial_response_comparison(model,physical_data=True)as compare:
    for i in range(5):comparisons.append(compare(json.loads((old/('r3-short-'+suffix)/'expected'/('trial-'+str(i)+'.json')).read_bytes()),json.loads((output/'native'/('trial-'+str(i)+'.json')).read_bytes())))
   assert all(x['response_preserved']for x in comparisons),'common_five_pattern_history_changed';probe=json.loads((output/'native/trial-5.json').read_bytes());times=probe['stimulus_times'];assert all(abs((times[i]-times[0])-v)<=1e-12 for i,v in enumerate([0.,.08,.24]));row=dict(tick=tick,policy=suffix,execution='completed',counts=terminal['counts'],condition_fingerprint=terminal['condition_fingerprint'],five_complete_common_history_responses_preserved=True,common_history_comparisons=comparisons,actual_probe_input_times=times,full_probe_prefix_before_differing_fourth_analysis_pending=True,model_frozen=True,new_training=False,new_calibration=False,scientific_verdict=None);write(c/(str(tick)+'-'+suffix+'-result.json'),row);results.append(row)
 write(c/'terminal.json',dict(execution='completed',intervention_cases=6,full_observations=48,all_common_histories_preserved=True,all_models_frozen=True,classification_summaries=[x['counts']for x in results],probe_prefix_analysis_pending=True,new_training=False,scientific_verdict=None,utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(c/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));traceback.print_exc();raise
