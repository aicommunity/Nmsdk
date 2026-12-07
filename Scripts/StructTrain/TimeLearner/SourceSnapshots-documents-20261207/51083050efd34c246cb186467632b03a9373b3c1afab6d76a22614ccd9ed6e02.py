from pathlib import Path
import json,sys
sys.dont_write_bytecode=True
root=Path(r'E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(root))
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,ALIAS_ADAPTER
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render,physical_trial_title
from Scripts.StructTrain.TimeLearner.runtime import file_record
out=Path(r'E:/Science-Repo/TimeLearner-Documents/2026-11-26-cap24-short-cadence-pair-fc14');assert not out.exists();out.mkdir();rows=[];restorations={};objects={}
for key,cache,sha,size in [('reset',Path(r'E:/Science-Repo/TimeLearner-Documents/2026-11-26-cap24-short-target-last-reset-fc3'),'0c1df40efe5caf360aecd1ccc4674511c7388e87d427b8c7727e3aba392bfa8b',830640),('preserve',Path(r'E:/Science-Repo/TimeLearner-Documents/2026-11-26-cap24-short-target-last-preserve-fc9'),'eece546a50711487e83697261f8717413e83a5259166a92dd893b072c69dc35a',899116)]:
 source=json.loads((cache/'source-result.json').read_bytes());assert source['members']==55 and source['counts']['TP']==1 and source['counts']['FP']==1 and source['counts']['TN']==6
 for name,ref in source['objects'].items():f=file_record(cache/'packed'/name);assert f['sha256']==ref['sha256']and f['size']==ref['size']
 f=file_record(cache/'packed/primary.tar.xz');assert f['sha256']==sha and f['size']==size
 (out/key).mkdir();restorations[key]=restore_native_bundle(cache/'packed/bundle.json',out/key/'restored',compatibility=ALIAS_ADAPTER);assert restorations[key]['archive_members_verified']==55
 by_id={r['sample_id']:r for r in source['rows']};primary=dict(kind='nmsdk_structtrain_external_object',schema_version=1,archive_root='/media/user/Data/Nmsdk-StructTrainExpArchive',object='objects/sha256/'+sha[:2]+'/'+sha,sha256=sha,bytes=size);objects[key]=primary
 for i in range(8):
  p=out/key/'restored/job/native'/('trial-'+str(i)+'.json');obs=json.loads(p.read_bytes());assert obs['valid']and obs['complete']and not obs['censored'];f=file_record(p);rows.append(dict(id='cap24-short-'+key+'-'+str(i),case_id='cap24-short-'+key,response=by_id[obs['sample_id']]['classification'],title='Короткий поток: '+physical_trial_title(obs),trial_id=obs['trial_id'],sample_id=obs['sample_id'],model_revision=obs['model_before'],reset_policy=obs['reset_policy'],primary=primary,observation=dict(path=p.relative_to(out).as_posix(),bytes=f['size'],sha256=f['sha256'])))
(out/'restoration.json').write_text(json.dumps(restorations,indent=2)+'\n');spec=dict(kind='timelearner_scientific_trial_figure_sources',schema_version=1,trials=rows);(out/'scientific-figure-sources.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');result=render(out/'scientific-figure-sources.json',out/'scientific-figures');receipt=dict(figures=len(result['figures']),PNG=32,observations=16,visually_reviewed=False,new_native_calculation=False,primary_objects=objects);(out/'render-result.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
