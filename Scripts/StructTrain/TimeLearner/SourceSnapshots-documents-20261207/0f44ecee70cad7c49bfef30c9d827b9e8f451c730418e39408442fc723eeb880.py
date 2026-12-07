from pathlib import Path
import json,sys
sys.dont_write_bytecode=True
root=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(root))
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,ALIAS_ADAPTER
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render,physical_trial_title
from Scripts.StructTrain.TimeLearner.runtime import file_record
out=Path('E:/Science-Repo/TimeLearner-Documents/2026-11-26-q3-cadence-r0-eu18');rows=[]
for phase in ['reset','preserve']:
 base=out/phase;catalog=json.loads((base/'primary-catalog.json').read_bytes());refs=catalog['objects']
 for name,ref in refs.items():r=file_record(base/'packed'/name);assert r['sha256']==ref['sha256']and r['size']==ref['bytes']
 result=restore_native_bundle(base/'packed/bundle.json',base/'restored',compatibility=ALIAS_ADAPTER);assert result['archive_members_verified']==77;(base/'restoration.json').write_text(json.dumps(result,indent=2)+'\n');run=base/'restored/run';manifest=json.loads((run/'run-manifest.json').read_bytes());metrics=manifest['analysis']['metrics'];by_id={r['trial_id']:r for r in metrics['trials']}
 for i in range(8):
  p=run/'native'/('trial-'+str(i)+'.json');o=json.loads(p.read_bytes());assert o['complete']and o['valid']and not o['censored'];record=file_record(p);rows.append(dict(id='q3-cadence-r0-'+phase+'-'+str(i),case_id='q3-cadence-r0-pair',response=by_id[o['trial_id']]['classification'],title=('Сброс перед каждой пробой: 'if phase=='reset'else'Поток с сохранением динамики: ')+physical_trial_title(o),trial_id=o['trial_id'],sample_id=o['sample_id'],model_revision=o['model_before'],reset_policy=o['reset_policy'],primary=refs['primary.tar.xz'],observation=dict(path=p.relative_to(out).as_posix(),bytes=record['size'],sha256=record['sha256'])))
spec=dict(kind='timelearner_scientific_trial_figure_sources',schema_version=1,trials=rows);(out/'scientific-figure-sources.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n',encoding='utf8');result=render(out/'scientific-figure-sources.json',out/'scientific-figures');print(json.dumps(dict(figures=len(result['figures']),PNG=32,source_observations=16,output=str(out),visual_review_pending=True)))
