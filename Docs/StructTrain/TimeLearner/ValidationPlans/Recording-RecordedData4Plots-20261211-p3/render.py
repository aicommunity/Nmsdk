import sys,os,json,shutil,hashlib,struct
from pathlib import Path
control=Path(__file__).parent;q=json.loads((control/'request.json').read_bytes());source=Path(q['source']);out=Path(q['output']);cache=Path(q['cache']);sys.path.insert(0,str(source))
os.environ.update(MPLCONFIGDIR=str(out/'mplconfig'),TEMP=str(out/'tmp'),TMP=str(out/'tmp'),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1');(out/'tmp').mkdir()
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner import tree_primary_bundle
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.native_calibration_worker import audit_run_manifest
from Scripts.StructTrain.TimeLearner.calibration_transaction_reports import render_calibration_run
from Scripts.StructTrain.TimeLearner.plotting import plotting_runtime
from Scripts.StructTrain.TimeLearner.recording_members import check_path
from Scripts.StructTrain.TimeLearner.recording_proofs import job_proof_source
from Scripts.StructTrain.TimeLearner.recording_calibration import decode_calibration_matrix
from Scripts.StructTrain.TimeLearner.recording_audit import validate_capture_digest
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
plotting=plotting_runtime();before=source_closure(source/'Rdk')
import subprocess
assert subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],creationflags=0x08000000).decode().strip()==q['source_commit']
for name,sha in q['input_hashes'].items():assert hashlib.sha256((cache/name).read_bytes()).hexdigest()==sha
refs=json.loads((cache/'Data4-references.json').read_bytes())
for name,ref in refs.items():
 p=cache/name if name=='result.json' else cache/'bundle'/name;r=file_record(p);assert r['sha256']==ref['sha256'] and r['size']==ref['bytes']
restored=tree_primary_bundle.restore(cache/'result.json',out/'restored')
descriptor=json.loads((cache/'result.json').read_bytes());expected_audits=json.loads((cache/'linux-restored-audits.json').read_bytes())['audits'];view=out/'analysis';view.mkdir();audits={};plots=[];digests=[]
# Keep the complete independent-file restore. Build a separate analysis view
# from signed manifest paths; original glog link records remain in the bundle.
# No source file or restored alias is deleted or overwritten.
for label in descriptor['source_roots']:
 root=out/'restored'/label;target=view/label;target.mkdir();manifest=load(root/'run-manifest.json')
 assert manifest['sha256']==canonical_model_sha256({k:v for k,v in manifest.items() if k!='sha256'})
 rows=manifest['artifacts']+[dict(path='run-manifest.json',bytes=(root/'run-manifest.json').stat().st_size,sha256=hashlib.sha256((root/'run-manifest.json').read_bytes()).hexdigest())]
 for row in rows:
  check_path(row['path']);p=root/row['path'];assert p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root.resolve())
  old=file_record(p);assert old['size']==row['bytes'] and old['sha256']==row['sha256']
  new=target/row['path'];new.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,new);assert file_record(new)['sha256']==row['sha256'] and file_record(p)==old
 audits[label]=audit_run_manifest(target/'run-manifest.json');assert audits[label]==expected_audits[label]
 if not label.endswith('-nmrec'):continue
 digest=hashlib.sha256();trial_count=sample_count=0
 def u64(value):digest.update(struct.pack('<Q',value))
 def number(value):digest.update(struct.pack('<d',value))
 def text(value):
  raw=value.encode('utf-8');u64(len(raw));digest.update(raw)
 def values(row):
  u64(len(row))
  for value in row:number(value)
 with job_proof_source(target/'native') as context:
  report=load(target/'native/transaction.json');matrices=[row['matrix'] for row in report['candidates']]+[report['confirmation']]
  for matrix in matrices:
   decoded=decode_calibration_matrix(matrix,proof_source=context)
   for request,observation in zip(decoded['requests'],decoded['observations']):
    assert request['run_id']==observation['run_id'] and request['trial_id']==observation['trial_id']
    trial_count+=1;u64(trial_count);text(request['run_id']);text(request['trial_id']);u64(len(observation['samples']));u64(int(request['record_threshold_potential']))
    for sample in observation['samples']:
     number(sample['time']);number(sample['stimulus']);values(sample['soma']);number(sample['lt_output'])
     if request['record_threshold_potential']:number(sample['lt_potential'])
     values(sample['stimulus_history']);values(sample['spike_history']);sample_count+=1
 capture=load(target/'native/recognition-capture.json');validate_capture_digest(capture,recognition=True)
 assert trial_count==capture['trials'] and sample_count==capture['samples'] and digest.hexdigest()==capture['sha256_samples'],'python_reader_raw_bits_changed'
 digests.append(dict(model=label,samples=sample_count,trials=trial_count,sha256_samples=digest.hexdigest(),matches_cpp_capture=True))
 destination=out/('plots-'+label.removesuffix('-nmrec'));result=render_calibration_run(target/'run-manifest.json',destination)
 assert not list(destination.rglob('*.csv')),'automatic_csv_export'
 images=[file_record(p) for p in sorted(destination.rglob('*.png'))];assert images;plots.append(dict(model=label,result=result,images=images,visual_acceptance_complete=False))
assert source_closure(source/'Rdk')==before
for name,sha in q['input_hashes'].items():assert hashlib.sha256((cache/name).read_bytes()).hexdigest()==sha
result=dict(kind='recorded_data4_windows_reanalysis',schema_version=1,execution='completed',restore=restored,source_Data4_refs=refs,run_manifests=4,audits=audits,python_reader_digests=digests,plots=plots,plotting_runtime=plotting,complete_independent_file_restore_retained=True,analysis_view='only signed RunManifest regular artifact paths; original glog links retained in source descriptor/full restore',visual_acceptance_complete=False,native_execution=False,full_R1_R4_acceptance=False,scientific_verdict=None)
with (out/'result.json').open('x',encoding='utf-8') as stream:json.dump(result,stream,indent=2)
print('Data4 restore, four portable audits, Python/C++ raw digests and compact report renderers passed')
