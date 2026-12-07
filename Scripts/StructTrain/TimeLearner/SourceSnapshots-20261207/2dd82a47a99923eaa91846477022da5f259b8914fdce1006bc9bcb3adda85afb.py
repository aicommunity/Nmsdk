from pathlib import Path
import hashlib,json,os,sys,traceback
c=Path(sys.argv[1]);b=Path('C:/Projects/TimeLearnerWorker');source=b/'controls/scorer-duration-corrected-dl11/source';deps=b/'reporting-libs-heldout-dl14';sys.path.insert(0,str(deps));sys.path.insert(0,str(source));sys.dont_write_bytecode=True;os.environ['MPLCONFIGDIR']=str(c/'mpl-config');os.environ['MPLBACKEND']='Agg';os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import _artifact_records
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.reports import render_physical_data_evaluation
from Scripts.StructTrain.TimeLearner.plotting import plotting_runtime
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
request=load(c/'request.json');out=b/request['output'];native=b/'jobs'/request['source_job']/'native';assert not out.exists();out.parent.mkdir(parents=True,exist_ok=True)
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
 snapshot=load(b/'controls/scorer-duration-corrected-dl11/source-snapshot.json');assert snapshot['root_commit']==request['source_python_commit']
 for name,r in snapshot['files'].items():
  raw=(source/name).read_bytes();assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256']
 before=file_record(native/'execution.json');execution=load(native/'execution.json');_artifact_records(native,execution);audit=load(native.parent/'audit.json');assert audit['frozen_model_verified']and audit['metrics']['model_revision']==request['source_model_revision'];write(c/'plotting-runtime.json',plotting_runtime())
 result=render_physical_data_evaluation(native/'evaluation.json',native/'model.json',out);manifest=load(out/'manifest.json');assert len(manifest['declared_trials'])==8 and not manifest['missing_observation_ids']and len(manifest['figures'])==manifest['expected_trial_soma_pairs']==32
 spec,observations=load_physical_model_data_evaluation(native/'evaluation.json');timing=summarize_trial_timing(spec,observations,audit['metrics']);write(c/'timing.json',timing);_artifact_records(native,execution);assert before==file_record(native/'execution.json')
 write(c/'report-result.json',dict(kind='timelearner_Windows_actual_Classic_heldout_gallery',schema_version=1,result=result,cache=str(out),viewer=str(out/'index.html'),model_revision=request['source_model_revision'],actual_counts=audit['metrics']['pooled_counts'],PNG_files=sum(p.is_file()for p in out.rglob('*.png')),all_eight_patterns_and_four_somas=True,native_input_overlay=True,source_execution=before,source_unchanged=True,visual_acceptance_complete=False,publication_ready=False,source_training_outcome='budget_exhausted',scientific_verdict=None))
except BaseException as e:write(c/'render-exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
