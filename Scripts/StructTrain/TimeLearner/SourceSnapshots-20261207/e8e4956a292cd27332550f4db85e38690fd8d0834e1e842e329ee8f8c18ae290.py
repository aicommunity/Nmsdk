from pathlib import Path
import sys,os,json,datetime,traceback,ctypes,time
sys.dont_write_bytecode=True;b=Path('D:/Projects/TimeLearnerWorker');c=b/'controls/branch-fourth-reference-launch-fp28';actor=b/'source-native-closing-admission-fp12';log=(c/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log

def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write(chr(10));f.flush();os.fsync(f.fileno())
try:
 api=ctypes.WinDLL('kernel32',use_last_error=True);api.GetCurrentProcess.restype=ctypes.c_void_p;api.GetProcessTimes.argtypes=[ctypes.c_void_p]+[ctypes.POINTER(ctypes.c_ulonglong)]*4;times=[ctypes.c_ulonglong()for _ in range(4)];assert api.GetProcessTimes(api.GetCurrentProcess(),*[ctypes.byref(x)for x in times]);write(c/'owner.json',dict(pid=os.getpid(),creation_filetime=str(times[0].value)))
 sys.path.insert(0,str(actor));from Scripts.StructTrain.TimeLearner import prepared_physical_study as study
 from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 from Scripts.StructTrain.TimeLearner.native_evidence import equal
 study._actor(actor,'bae263b991feb5c82b6c85b2aea5565847efff9f');start=time.monotonic();write(c/'waiting.json',dict(reason='waiting_for_independent_19_test_source_gate',gate_unit='timelearner-native-closing-gate-fp1.service',root_commit='bae263b991feb5c82b6c85b2aea5565847efff9f',maximum_wait_seconds=7200,native_experiment_started=False))
 while not(c/'gate-acceptance.json').is_file():
  assert time.monotonic()-start<7200,'gate_wait_timeout_no_native_started';assert not(c/'cancel.request').exists(),'cancelled_before_native';time.sleep(10)
 gate=json.loads((c/'gate-acceptance.json').read_bytes());assert gate['kind']=='timelearner_native_closing_source_gate_admission'and gate['schema_version']==1 and gate['root_commit']=='bae263b991feb5c82b6c85b2aea5565847efff9f'and gate['executed_tests']==19 and gate['assertion_status']=='passed'and gate['skipped']==[]and gate['all_primary_member_bytes_independently_verified'];write(c/'accepted-gate.json',dict(record=file_record(c/'gate-acceptance.json'),admission=gate))
 results=[];historical=b/'jobs/branch-r3-historical-reference-fp24/restored'
 for suffix in ['reset','preserve']:
  run='branch-fourth-t960-'+suffix+'-win8-fp19';controls=b/'controls'/run;output=b/'jobs'/run;assert not output.exists(),'reference_output_already_exists';write(c/(suffix+'-started.json'),dict(controls=str(controls),utc=datetime.datetime.now(datetime.timezone.utc).isoformat()));study.run(controls);terminal=json.loads((output/'terminal.json').read_bytes());model=json.loads((b/'jobs'/(run+'-inputs')/'model.json').read_bytes());comparisons=[]
  with trial_response_comparison(model,physical_data=True)as compare:
   for i in range(8):comparisons.append(compare(json.loads((historical/('r3-short-'+suffix)/'expected'/('trial-'+str(i)+'.json')).read_bytes()),json.loads((output/'native'/('trial-'+str(i)+'.json')).read_bytes())))
  last=json.loads((output/'native/trial-7.json').read_bytes());quiet=last['end']-last['stimulus_times'][-1];record=dict(kind='timelearner_fourth_reference_same_protocol_response_comparison',schema_version=1,case=suffix,comparisons=comparisons,all_eight_waveforms_and_events_preserved=all(x['response_preserved']for x in comparisons),counts=terminal['counts'],final_quiet_tail_seconds=quiet,source_historical_catalog='experiments/2026-11-26/Branch-r3-reference-fp23.json',model_revision=terminal['model_revision'],threshold=terminal['threshold'],new_training=False,scientific_verdict=None);write(c/(suffix+'-comparison.json'),record);assert record['all_eight_waveforms_and_events_preserved'];assert quiet>2 or equal(quiet,2);results.append(record)
 write(c/'terminal.json',dict(execution='completed',reference_cases=2,compared_full_observations=16,all16_full_responses_preserved=True,new_intervention_cases_not_started=True,new_training=False,scientific_verdict=None,utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(c/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));traceback.print_exc();raise
