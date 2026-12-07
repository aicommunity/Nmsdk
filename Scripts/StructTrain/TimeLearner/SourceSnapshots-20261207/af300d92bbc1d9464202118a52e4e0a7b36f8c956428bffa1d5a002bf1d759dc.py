from pathlib import Path
import hashlib,json,os,sys
c=Path(sys.argv[1]);d=json.loads((c/'declaration.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
for name,folder in [('MPLCONFIGDIR','matplotlib-cache'),('XDG_CACHE_HOME','xdg-cache')]:
 p=c/folder;p.mkdir();os.environ[name]=str(p)
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_run_manifest
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
manifest=Path(d['manifest']);before=file_record(manifest);assert before['sha256']==d['manifest_sha256']
assert audit_run_manifest(manifest)['run_evidence_consistent'];v=json.loads(manifest.read_bytes());metrics=v['analysis']['metrics'];assert len(metrics['trials'])==27
archive=dict(kind='nmsdk_structtrain_external_object',schema_version=1,archive_root='/media/user/Data/Nmsdk-StructTrainExpArchive',object='objects/sha256/5c/5cfcd21f366ada7badd247a19a9d4b86e20b66c11f329018aa8f2634294239ca',sha256='5cfcd21f366ada7badd247a19a9d4b86e20b66c11f329018aa8f2634294239ca',bytes=2698140)
out=Path(d['output']);out.mkdir();inputs=out/'inputs';inputs.mkdir();rows=[];hashes={}
for row in metrics['trials']:
 i=row['presentation_index'];p=manifest.parent/f'native/trial-{i}.json';raw=p.read_bytes();h=hashlib.sha256(raw).hexdigest()
 record=next(r for r in v['artifacts'] if r['path']==f'native/trial-{i}.json');assert record['sha256']==h and record['bytes']==len(raw)
 observed=json.loads(raw);assert observed['trial_id']==row['trial_id'];assert len(observed['samples'])==4001
 target=inputs/f'trial-{i:02d}.json';target.write_bytes(raw);hashes[str(p)]=h
 intervals=' '.join(format(1000*x,'.6g') for x in observed['pattern_isi'][1:])
 title=('Целевой паттерн' if row['label']=='target' else 'Отвлекающий паттерн '+str(i+1))+'  Интервалы '+intervals+' мс'
 rows.append(dict(id=f'classic-new-foil-{i:02d}',case_id='classic-new-foil-m4-20261121',primary=archive,
  observation=dict(path=target.relative_to(out).as_posix(),bytes=len(raw),sha256=h),trial_id=row['trial_id'],sample_id=row['sample_id'],
  model_revision=metrics['model_revision'],response=row['classification'],title=title))
spec=out/'sources.json';spec.write_text(json.dumps(dict(kind='timelearner_scientific_trial_figure_sources',schema_version=1,trials=rows),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
result=render(spec,out/'figures',matplotlib_libs=d['matplotlib_libs']);assert len(result['figures'])==d['expected_trials']
assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in hashes.items()) and file_record(manifest)==before
summary=dict(kind='timelearner_russian_new_foil_figure_completion',schema_version=1,source_manifest_sha256=before['sha256'],source_archive=archive,
 trial_count=len(result['figures']),all_patterns_with_actual_input_overlay=True,source_files_unchanged=True,
 source_samples_per_trial=4001,downsampling=False,classification_recomputed=False,visually_reviewed=False,publication_ready=False,
 figure_catalog=file_record(out/'figures/manifest.json'),scientific_verdict=None)
(c/'render-result.json').write_text(json.dumps(summary,indent=2)+'\n')
