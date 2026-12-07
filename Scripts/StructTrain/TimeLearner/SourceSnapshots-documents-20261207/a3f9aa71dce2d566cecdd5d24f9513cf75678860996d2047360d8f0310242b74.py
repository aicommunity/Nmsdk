from pathlib import Path
import json,sys,shutil,os
sys.dont_write_bytecode=True
root=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(root))
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,ALIAS_ADAPTER
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render,physical_trial_title
from Scripts.StructTrain.TimeLearner.runtime import file_record
out=Path('E:/Science-Repo/TimeLearner-Documents/2026-11-26-q3-rotation4-preserve-fi5');assert shutil.disk_usage(out).free>=2*1024**3;record=json.loads((out/'primary-catalog.json').read_bytes());refs=record['objects']
assert file_record(out/'primary-catalog.json')['sha256']=='d291ef4d5e01b9bcde83d8430319db217fe8bc7eaeca977adb11f37ee0e94811'
for name,ref in refs.items():f=file_record(out/'packed'/name);assert f['sha256']==ref['sha256']and f['size']==ref['bytes']
restoration=restore_native_bundle(out/'packed/bundle.json',out/'restored',compatibility=ALIAS_ADAPTER);assert restoration['archive_members_verified']==77;(out/'restoration.json').write_text(json.dumps(restoration,indent=2)+'\n');run=out/'restored/run';manifest=json.loads((run/'run-manifest.json').read_bytes());metrics={r['trial_id']:r for r in manifest['analysis']['metrics']['trials']};rows=[]
for i in range(8):
 p=run/'native'/('trial-'+str(i)+'.json');obs=json.loads(p.read_bytes());assert obs['valid']and obs['complete']and not obs['censored'];f=file_record(p);rows.append(dict(id='q3-rotation4-preserve-'+str(i),case_id='q3-rotation4-preserve',response=metrics[obs['trial_id']]['classification'],title='Цель на пятой позиции: '+physical_trial_title(obs),trial_id=obs['trial_id'],sample_id=obs['sample_id'],model_revision=obs['model_before'],reset_policy=obs['reset_policy'],primary=refs['primary.tar.xz'],observation=dict(path=p.relative_to(out).as_posix(),bytes=f['size'],sha256=f['sha256'])))
spec=dict(kind='timelearner_scientific_trial_figure_sources',schema_version=1,trials=rows);(out/'scientific-figure-sources.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');shutil.copyfile(Path(os.environ['TEMP'])/'timelearner-render-q3-rotation4-preserve-fi6.py',out/'renderer.py');shutil.copyfile(root/'Scripts/StructTrain/TimeLearner/publications/plot_algorithm_trials.py',out/'plot_algorithm_trials.py');result=render(out/'scientific-figure-sources.json',out/'scientific-figures');print(json.dumps(dict(figures=len(result['figures']),PNG=16,observations=8,visually_reviewed=False)))
