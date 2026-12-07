from pathlib import Path
import hashlib,json,sys,traceback
b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-json-transport-a1';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True;c=b/'controls/windows-long-model-baseline-a2';out=b/'jobs/windows-long-model-baseline-a2/evaluation';out.mkdir(exist_ok=False)
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.recorded_diagnostic_matrix import audit_recorded_source
from Scripts.StructTrain.TimeLearner.composite_primary import filesystem_primary_resolver
from Scripts.StructTrain.TimeLearner.phasea_matrix import extract
from Scripts.StructTrain.TimeLearner.stock_stopped_evaluation import job_for
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import _snapshot_source,_load_source_case,validate_job,audit_execution
from Scripts.StructTrain.TimeLearner.job_source_transport import make_envelope
from Scripts.StructTrain.TimeLearner.native_cli import inspect_native_cli
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.n1_protocol_robustness import _write

def write(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
try:
 spec=load(c/'specification.json');native=Path(spec['carrier'])/'source';package=load(native/'train_stopped_state.json');summary=load(native/'train_stopped_summary.json');assert package['sha256']==spec['package_sha256'] and package['model_revision']==spec['model_revision'] and package['training_outcome']=='budget_exhausted';audit=audit_recorded_source(package,summary);write(out/'embedded-source-audit.json',audit)
 from Scripts.StructTrain.TimeLearner.recorded_diagnostic_matrix import recorded_source_archive
 from Scripts.StructTrain.TimeLearner.composite_primary import capture_primary_blobs,write_primary_snapshot
 archive=recorded_source_archive(package);references=[t['primary_ref'] for g in archive['records'] for t in g['raw_trials']];primary=capture_primary_blobs(archive['primary_blobs'],references,archive['maximum_total_primary_bytes']);source=out/'recorded-source';write_primary_snapshot(primary,source);del primary
 (source/'train_stopped_state.json').write_bytes((native/'train_stopped_state.json').read_bytes());(source/'train_stopped_summary.json').write_bytes((native/'train_stopped_summary.json').read_bytes());native=source
 audit=audit_recorded_source(package,summary,external_resolver=filesystem_primary_resolver(native));write(out/'source-audit.json',audit)
 matrix=extract((c/'phasea.xml').read_bytes(),(c/'phasea.csv').read_bytes(),'1c1464e248f8744e858bd66df0be99e39969fd65');write(out/'matrix.json',matrix);model=package['configuration']['model'];assert model['branch'] and len(model['inputs'])==4 and model['initial_threshold']==100
 row=dict(name='branch',model_revision=package['model_revision'],topology='Branch',initial_threshold=model['initial_threshold']);job=job_for(row,package,matrix);assert len(job['trials'])==8 and all(t['reset_policy']=='reset_per_trial' and t['duration']==2 for t in job['trials']);inputs=out/'input';inputs.mkdir();snapshot=_snapshot_source(native/'train_stopped_state.json',inputs/'source',diagnostic=True);source_case=_load_source_case('diagnostic-evaluate',snapshot);validate_job('diagnostic-evaluate',job,source_case);_write(inputs/'job.json',job);_write(inputs/'native-job-source.json',make_envelope(job,snapshot,inputs));runtime=load(c/'native-runtime.json');write(out/'cli.json',inspect_native_cli(runtime,['diagnostic-evaluate'],require_file_source=True));write(out/'evaluation-started.json',dict(trials=8,source_package_sha256=spec['package_sha256'],source_model_revision=spec['model_revision'],training_completed=False,threshold=100,scientific_verdict=None))
 result=execute(runtime,['--app-ini',runtime['app_ini']['path'],'--timelearner-diagnostic-evaluate',str(inputs/'native-job-source.json'),'--timelearner-output',str(out/'native')],Path(runtime['executable']['path']).parent,out/'process',memory_bytes=8*1024**3,maximum_processes=64,maximum_wall_seconds=2700,lock_file=b/'locks/worker.lock',cooperative_capture=True);write(out/'process-result.json',result);assert result['execution']=='completed' and result['all_processes_closed'] and result['runtime_provenance']=='loaded_files_captured'
 audit=audit_execution('diagnostic-evaluate',out/'native',job,source_case);write(out/'audit.json',audit);assert audit['metrics']['diagnostic_only'] is True and audit['metrics']['evaluation_verdict'] is None;write(out/'terminal.json',dict(native_execution_and_observations_checked=True,trials=8,training_completed=False,scientific_verdict=None))
except BaseException as e:
 write(out/'exception.json',dict(reason=str(e),traceback=traceback.format_exc()));raise
