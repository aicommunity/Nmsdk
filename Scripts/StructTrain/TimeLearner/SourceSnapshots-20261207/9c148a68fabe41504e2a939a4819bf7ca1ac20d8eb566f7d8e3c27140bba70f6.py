from pathlib import Path
import datetime,json,sys
b=Path('C:/Projects/TimeLearnerWorker');c=Path(sys.argv[1])
sys.path.insert(0,str(b/'source-physical-threshold-DATA3-sdk43-win-dg21'));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import _artifact_records
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.runtime import file_record
prior=b/'controls/heldout-report-isolated-dm5';cache=b/'report-cache/Classic-policy4-heldout-eight-dm5'
terminal=json.loads((prior/'terminal.json').read_bytes())
assert terminal['report']['all_eight_patterns_and_four_somas'] and terminal['report']['source_unchanged']
manifest=json.loads((cache/'manifest.json').read_bytes())
assert len(manifest['declared_trials'])==8 and not manifest['missing_observation_ids']
assert len(manifest['figures'])==manifest['expected_trial_soma_pairs']==32
native=b/'jobs/classic-policy4-data3-matched-duration-heldout-dk19/native'
execution=json.loads((native/'execution.json').read_bytes());_artifact_records(native,execution)
before=file_record(native/'execution.json');files={}
for root in [prior,b/'controls/heldout-report-isolated-dl14',cache]:
    for p in root.rglob('*'):
        if '.git' in p.relative_to(root).parts:continue
        assert not p.is_symlink() and not p.is_junction()
        if p.is_file():files[root.relative_to(b).as_posix()+'/'+p.relative_to(root).as_posix()]=p
for name in ('request.json','worker.py','packer.py','controls.bundle','runtime.json'):
    files['controls/heldout-cache-archive-dm10/'+name]=c/name
assert sum(p.stat().st_size for p in files.values())<=5*1024**3
package=create_native_bundle(files,c/'package',dictionary_bytes=32*1024**2,deduplicate_content=True)
assert before==file_record(native/'execution.json');_artifact_records(native,execution)
r=dict(kind='timelearner_Windows_Classic_heldout_complete_cache_archive',schema_version=1,
       observed_host_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
       primary=file_record(c/'package/primary.tar.xz'),bundle=file_record(c/'package/bundle.json'),
       members=len(files),expanded_bytes=package['expanded_bytes'],
       PNG_files=sum(p.is_file() for p in cache.rglob('*.png')),report=terminal['report'],
       resolved_packages=terminal['installed_packages'],source_native_execution=before,
       upstream_primary_catalog='experiments/2026-11-24/Classic-policy4-heldout-eight-and-unique15-dl13.json',
       previous_failed_plot_preparation_preserved=True,source_data_deleted=False,
       visual_acceptance_complete=False,publication_ready=False,scientific_verdict=None)
(c/'package-result.json').write_bytes((json.dumps(r,indent=2)+'\n').encode())
