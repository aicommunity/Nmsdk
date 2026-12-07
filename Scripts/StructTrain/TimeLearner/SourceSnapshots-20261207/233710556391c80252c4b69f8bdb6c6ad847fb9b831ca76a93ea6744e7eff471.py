from pathlib import Path
import sys,os,json,hashlib,traceback,subprocess
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];O.mkdir();log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.prepared_physical_export import prepare_threshold,run
from Scripts.StructTrain.TimeLearner.contained_process import inspect
try:
 if file_record(C/'worker.py')['sha256']!=q['worker_sha256']:raise ValueError('Fast3_threshold_worker_changed')
 if file_record(Path(q['source_model']))!=q['source_model_record'] or file_record(Path(q['runtime']))!=q['runtime_record']:raise ValueError('Fast3_original_model_or_runtime_changed')
 P=Path(q['baseline']);proposal=P/'threshold-proposal.json';terminal=json.loads((P/'terminal.json').read_bytes())
 if file_record(proposal)!=q['proposal']or not inspect(P/'baseline/process/contained')['all_processes_closed']or terminal['complete_observations']!=8:raise ValueError('Fast3_original_baseline_not_complete')
 v=json.loads(proposal.read_bytes())
 if v['status']!='candidate'or v['threshold']!=q['threshold']:raise ValueError('Fast3_threshold_not_original_declared_candidate')
 CC=B/'requests'/(q['job_id']+'-native');I=B/'readbacks'/(q['job_id']+'-inputs');N=B/'readbacks'/(q['job_id']+'-native')
 plan=dict(kind='timelearner_prepared_physical_threshold_plan',schema_version=1,source_data=file_record(Path(q['source_model'])),runtime_manifest=file_record(Path(q['runtime'])),sdk_source=q['sdk'],python_source=q['actor'],controls=str(CC),inputs=str(I),output=str(N),job_id=q['job_id']+'-native',threshold=q['threshold']);write_json_record(O/'plan.json',plan,output_root=O);prepare_threshold(O/'plan.json')
 spec=json.loads((CC/'specification.json').read_bytes());spec['disk']['minimum_free_bytes']=32*1024**3;(CC/'specification.json').write_text(json.dumps(spec,indent=2)+'\n','utf8');(CC/'.gitattributes').write_bytes(b'* -text\n')
 for args in [('init','-q'),('add','.'),('-c','user.name=TimeLearner','-c','user.email=timelearner@local','commit','-qm','Native threshold candidate from actual complete Classic Ns Fast3 baseline; no source Train repeated')]:subprocess.run(['git','-C',str(CC),*args],capture_output=True,check=True)
 write_json_record(O/'prepared.json',dict(controls=str(CC),controls_commit=subprocess.check_output(['git','-C',str(CC),'rev-parse','HEAD'],text=True).strip(),specification=file_record(CC/'specification.json')),output_root=O)
 run(CC)
 result=json.loads((N/'terminal.json').read_bytes())
 if not result['physical_roundtrip_verified']or not inspect(N/'process/contained')['all_processes_closed']:raise ValueError('Fast3_threshold_native_import_not_verified')
 write_json_record(O/'terminal.json',dict(execution='completed',validity='valid_native_threshold_candidate_not_calibration',threshold=q['threshold'],model=file_record(N/'native/model.json'),native_terminal=file_record(N/'terminal.json'),calibration_confirmed=False,real_confirmation_and_Test_pending=True,source_Train_failure_preserved=True,new_Train=False,scientific_verdict=None),output_root=O)
except BaseException as e:
 write_json_record(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True,new_Train=False),output_root=O);raise
