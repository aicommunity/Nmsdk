from pathlib import Path
import hashlib,json,struct,sys
b=Path('C:/Projects/TimeLearnerWorker');c=Path(sys.argv[1])
source=b/'controls/scorer-duration-corrected-dl11/source';sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import _artifact_records
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation,score_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.runtime import file_record
def write(p,value):p.write_bytes((json.dumps(value,indent=2,allow_nan=False)+'\n').encode())
snapshot=load(b/'controls/scorer-duration-corrected-dl11/source-snapshot.json')
assert snapshot['root_commit']=='b41e9f9f1cd0222ebeb3b5a77041868afbc4f940'
for name,expected in snapshot['files'].items():
    raw=(source/name).read_bytes();assert len(raw)==expected['bytes']and hashlib.sha256(raw).hexdigest()==expected['sha256']
prior=b/'controls/heldout-report-isolated-dm5';cache=b/'report-cache/Classic-policy4-heldout-eight-dm5'
error=load(prior/'render-exception.json');assert error['reason']=="'declared_trials'"
native=b/'jobs/classic-policy4-data3-matched-duration-heldout-dk19/native'
execution=load(native/'execution.json');before=file_record(native/'execution.json');_artifact_records(native,execution)
spec,observations=load_physical_model_data_evaluation(native/'evaluation.json');model=load(native/'model.json')
assert model['model_revision']=='eee84b64692115508ccd8ca7e69b29477d29198b9b0758e69f16a781f4093367'
copied_spec,copied_observations=load_physical_model_data_evaluation(cache/'primary/evaluation.json')
def semantic_spec(value):
    return {**value,'trials':sorted([{k:v for k,v in row.items()if k!='observation'}for row in value['trials']],key=lambda row:row['trial_id'])}
assert sha(semantic_spec(spec))==sha(semantic_spec(copied_spec))
assert sha(model)==sha(load(cache/'primary/model.json'))
original={o['trial_id']:sha(o)for o in observations};copied={o['trial_id']:sha(o)for o in copied_observations}
assert len(original)==8 and original==copied
metrics=score_physical_model_data_evaluation(spec,observations,model)
assert metrics['validity']=='valid' and metrics['pooled_counts']['TP']==1 and metrics['pooled_counts']['TN']==7
assert sha(metrics)==sha(load(cache/'analysis.json'))
assert sha(summarize_trial_timing(spec,observations,metrics))==sha(load(cache/'timing-summary.json'))
manifest=load(cache/'manifest.json')
assert manifest['kind']=='timelearner_visual_report'and manifest['schema_version']==1
assert manifest['purpose']=='physical_model_data_evaluation_diagnostic'and manifest['data_only']
assert manifest['run_id']==spec['run_id']and manifest['model_revision']==model['model_revision']
assert manifest['observation_validity']=='valid'and not manifest['training_certificate_transferred']and not manifest['calibration_confirmed']
assert manifest['expected_trial_soma_pairs']==32 and len(manifest['figures'])==32
expected_pairs={(row['trial_id'],index)for row in spec['trials']for index in range(4)}
assert {(row['trial_id'],row['descriptor']['index'])for row in manifest['figures']}==expected_pairs
declared={row['trial_id']:row for row in spec['trials']}
for figure in manifest['figures']:
    row=declared[figure['trial_id']]
    assert all(figure[key]==row[key]for key in ('sample_id','label','presentation_index'))
    assert figure['descriptor']['path']=='$.Soma'+str(figure['descriptor']['index']+1)+'.SumPotential'
    assert any(view['view']=='overview'for view in figure['views'])
    assert any(view['view']=='positive-lobe-detail-overview'for view in figure['views'])
    for view in figure['views']:
        assert not view['downsampling']
        if view['time_view']!='overview':assert view['minimum_native_tick_pixels_on_zoom']>=8
        assert len(view['files'])==3
        png=cache/view['files'][0];header=png.read_bytes()[:24]
        assert header[:8]==b'\x89PNG\r\n\x1a\n'and struct.unpack('>II',header[16:24])==(view['png_width'],view['png_height'])
lt=manifest['lt_decision_views'];assert lt['declared_trials']==lt['observed_trials']==8
assert lt['all_declared_trials_rendered'] and not lt['unavailable_trials']
sums=load(cache/'SHA256SUMS.json');actual={}
for p in cache.rglob('*'):
    assert not p.is_symlink()and not p.is_junction()
    if p.is_file()and p.name!='SHA256SUMS.json':actual[p.relative_to(cache).as_posix()]=file_record(p)['sha256']
assert sums==actual
_artifact_records(native,execution);assert before==file_record(native/'execution.json')
validation=dict(kind='timelearner_completed_physical_cache_revalidation',schema_version=1,
    source_python_root=snapshot['root_commit'],source_snapshot_files_verified=len(snapshot['files']),
    source_native_execution=before,cache=str(cache),manifest=file_record(cache/'manifest.json'),
    SHA256SUMS=file_record(cache/'SHA256SUMS.json'),files_verified=len(actual),
    PNG_files=sum(name.endswith('.png')for name in actual),complete_observations=8,trial_soma_pairs=32,
    counts=metrics['pooled_counts'],model_revision=model['model_revision'],
    full_source_and_copied_observations_equal=True,all_LT_trials_rendered=True,
    original_render_postcheck_failed=True,original_render_exit_code=1,
    corrected_postcheck_uses_physical_schema=True,original_failure_preserved=True,
    rerendered=False,native_model_not_rerun=True,visual_acceptance_complete=False,
    publication_ready=False,scientific_verdict=None)
write(c/'validation.json',validation)
files={}
roots=[prior,b/'controls/heldout-report-isolated-dl14',b/'controls/heldout-cache-archive-dm10',
       b/'controls/dimension-lifecycle-native-dn2',b/'controls/classic-third-pulse-sensitivity-dn7',
       b/'controls/queued-postcheck-correction-dn9',b/'controls/queued-postcheck-correction-dn17',
       b/'controls/windows-process-lifetime-ab-dn16',b/'controls/heldout-cache-validated-archive-dn10',
       b/'controls/dimension-lifecycle-native-dn12',b/'controls/classic-third-pulse-sensitivity-dn13',cache]
for root in roots:
    for p in root.rglob('*'):
        if '.git' in p.relative_to(root).parts:continue
        assert not p.is_symlink()and not p.is_junction()
        if p.is_file():files[root.relative_to(b).as_posix()+'/'+p.relative_to(root).as_posix()]=p
for name in ('worker.py','packer.py','request.json','runtime.json','controls.bundle','validation.json'):
    files['controls/heldout-cache-validated-archive-dn18/'+name]=c/name
assert sum(p.stat().st_size for p in files.values())<=5*1024**3
package=create_native_bundle(files,c/'package',dictionary_bytes=32*1024**2,deduplicate_content=True)
_artifact_records(native,execution);assert before==file_record(native/'execution.json')
result=dict(kind='timelearner_validated_Classic_heldout_cache_archive',schema_version=1,
    primary=file_record(c/'package/primary.tar.xz'),bundle=file_record(c/'package/bundle.json'),
    validation=file_record(c/'validation.json'),members=len(files),expanded_bytes=package['expanded_bytes'],
    report=validation,upstream_primary_catalog='experiments/2026-11-24/Classic-policy4-heldout-eight-and-unique15-dl13.json',
    failed_preparation_and_postcheck_attempts_preserved=True,unstarted_queues_interruption_preserved=True,
    native_model_not_rerun=True,visual_acceptance_complete=False,publication_ready=False,scientific_verdict=None)
write(c/'package-result.json',result)
