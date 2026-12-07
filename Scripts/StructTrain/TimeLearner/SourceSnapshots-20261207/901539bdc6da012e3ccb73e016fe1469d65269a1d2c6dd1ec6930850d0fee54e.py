from pathlib import Path
import json, os, sys, traceback
sys.dont_write_bytecode=True
c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);out.mkdir()
log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_run_manifest
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 actor=Path(q['actor']);before=_source_snapshot(actor,q['actor_commit']);write(out/'source-before.json',before)
 run=Path(q['source_run']);manifest=run/'run-manifest.json';comparison=Path(q['source_comparison']);nas=Path(q['archive_root'])
 assert inspect(run/'process/contained')['all_processes_closed']
 assert file_record(manifest)==q['source_manifest_record'] and file_record(comparison)==q['source_comparison_record']
 comp=load(comparison);assert comp['all_eight_waveforms_and_events_preserved']
 evidence=audit_run_manifest(manifest);write(out/'source-reaudit.json',evidence);assert evidence['run_evidence_consistent']
 job=load(run/'native/job.json');model=job['source_model_data'];modelpath=run/'native/model.json'
 assert load(modelpath)==model and model['model_revision']==q['model_revision'] and job['sha256']==sha({k:v for k,v in job.items()if k!='sha256'})
 observations={str(i):store(run/'native'/f'trial-{i}.json',nas)for i in range(8)}
 template={k:v for k,v in job.items()if k not in ['sha256','source_model_data']}
 document=dict(kind='timelearner_physical_eight_response_reference_subset',schema_version=1,model_revision=q['model_revision'],threshold=q['threshold'],model_data=store(modelpath,nas),job_template=template,observations=observations,source_manifest=store(manifest,nas),source_comparison=store(comparison,nas),source_original_primary=q['source_original_primary'],source_original_independent_reader=q['source_original_independent_reader'],new_Train=False,full_physical_export_replay_primary_archive=False,scope='Exact physical DATA and complete eight observations for frozen evaluation; source original 16-trial primary independently accepted; full new physical export replay provenance archive remains pending',scientific_verdict=None)
 p=out/'reference-subset.json';write(p,document);ref=store(p,nas)
 target=nas/'experiments/2026-11-28/Branch-Rs-cap24-physical8-reference-subset-fr1223.json';write(target,document)
 assert file_record(target)['sha256']==ref['sha256'] and _source_snapshot(actor,q['actor_commit'])==before and file_record(manifest)==q['source_manifest_record'] and file_record(comparison)==q['source_comparison_record']
 write(out/'terminal.json',dict(execution='completed',validity='valid',reference_catalog=ref,reference_catalog_path=str(target.relative_to(nas)),full_primary_archival_complete=False,new_Train=False,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
