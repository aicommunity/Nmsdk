from pathlib import Path
import json,sys
sys.dont_write_bytecode=True
root=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(root))
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,ALIAS_ADAPTER
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render,physical_trial_title
from Scripts.StructTrain.TimeLearner.runtime import file_record
out=Path('E:/Science-Repo/TimeLearner-Documents/2026-11-26-cap24-target-last-reset-fa4');source=json.loads((out/'source-result.json').read_bytes());assert source['members']==55 and source['counts']['TP']==1 and source['counts']['FP']==1 and source['counts']['TN']==6
for name,ref in source['objects'].items():f=file_record(out/'packed'/name);assert f['sha256']==ref['sha256']and f['size']==ref['size']
restoration=restore_native_bundle(out/'packed/bundle.json',out/'restored',compatibility=ALIAS_ADAPTER);assert restoration['archive_members_verified']==55;(out/'restoration.json').write_text(json.dumps(restoration,indent=2)+chr(10));run=out/'restored/job';by_id={r['sample_id']:r for r in source['rows']};rows=[];ref=source['objects']['primary.tar.xz'];primary=dict(kind='nmsdk_structtrain_external_object',schema_version=1,archive_root='/media/user/Data/Nmsdk-StructTrainExpArchive',object='objects/sha256/'+ref['sha256'][:2]+'/'+ref['sha256'],sha256=ref['sha256'],bytes=ref['size'])
for i in range(8):
 p=run/'native'/('trial-'+str(i)+'.json');obs=json.loads(p.read_bytes());assert obs['valid']and obs['complete']and not obs['censored'];f=file_record(p);rows.append(dict(id='cap24-target-last-reset-'+str(i),case_id='cap24-target-last-reset',response=by_id[obs['sample_id']]['classification'],title='Цель в последней позиции: '+physical_trial_title(obs),trial_id=obs['trial_id'],sample_id=obs['sample_id'],model_revision=obs['model_before'],reset_policy=obs['reset_policy'],primary=primary,observation=dict(path=p.relative_to(out).as_posix(),bytes=f['size'],sha256=f['sha256'])))
spec=dict(kind='timelearner_scientific_trial_figure_sources',schema_version=1,trials=rows);(out/'scientific-figure-sources.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+chr(10),encoding='utf-8');result=render(out/'scientific-figure-sources.json',out/'scientific-figures');print(json.dumps(dict(figures=len(result['figures']),PNG=16,observations=8,visually_reviewed=False,independent_primary_receipt_still_required=True)))
