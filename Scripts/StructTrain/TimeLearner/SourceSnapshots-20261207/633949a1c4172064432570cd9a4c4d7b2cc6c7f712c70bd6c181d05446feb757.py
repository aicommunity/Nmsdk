from pathlib import Path
from copy import deepcopy
import json,sys
b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-physical-repeat-win-ea9'));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
rows=[];normalized=[];runtime=[]
for cap in [8,24]:
 c=b/'controls'/('classic-n0-length4-cap'+str(cap)+'-dp17');job=load(c/'job.json');assert job['sha256']==sha({k:v for k,v in job.items()if k!='sha256'});j=deepcopy(job);j.pop('sha256');assert j['configuration']['search']['maximum_candidates_per_input']==cap;j['configuration'].pop('run_id');j['configuration']['search'].pop('maximum_candidates_per_input');normalized.append(j);r=load(c/'runtime.json');runtime.append(runtime_content_identity(r));s=load(c/'specification.json');rows.append(dict(cap=cap,job=file_record(c/'job.json'),runtime=file_record(c/'runtime.json'),native_wall_seconds=s['native_wall_seconds'],native_memory_bytes=s['native_memory_bytes'],search=job['configuration']['search'],training_maximum_wall_seconds=job['configuration']['maximum_wall_seconds'],maximum_model_ticks=job['maximum_model_ticks']))
print(json.dumps(dict(kind='timelearner_actual_cap8_cap24_condition_comparison',schema_version=1,same_all_job_fields_except_cap_and_attempt=normalized[0]==normalized[1],same_runtime_content=runtime[0]==runtime[1],same_native_wall_and_memory=rows[0]['native_wall_seconds']==rows[1]['native_wall_seconds']and rows[0]['native_memory_bytes']==rows[1]['native_memory_bytes'],cases=rows,normalization_scope='only top-level sha256 and configuration.run_id and search.maximum_candidates_per_input omitted',scientific_verdict=None)))
