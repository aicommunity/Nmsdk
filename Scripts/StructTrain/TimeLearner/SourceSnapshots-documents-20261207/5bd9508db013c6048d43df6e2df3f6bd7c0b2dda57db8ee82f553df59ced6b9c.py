from pathlib import Path
import json,sys,shutil,os,datetime,hashlib,subprocess,html,traceback
sys.dont_write_bytecode=True
repo=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(repo))
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render,physical_trial_title
from Scripts.StructTrain.TimeLearner.runtime import file_record
out=Path('E:/Science-Repo/TimeLearner-Documents/2026-11-26-Branch32-scientific-fj10');projection=json.loads((out/'restored/projection.json').read_bytes());source_file=repo/'Scripts/StructTrain/TimeLearner/publications/plot_algorithm_trials.py';plot_bytes=source_file.read_bytes();head=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip();assert head=='a9523e70cf5f9fd7f0e08ee9cb19c5e7235a6e7d';progress=out/'batch-render-fj17.json';assert not progress.exists();state=dict(kind='timelearner_Branch32_scientific_gallery_batch',schema_version=1,pid=os.getpid(),python=sys.executable,source_root=head,plot_source_sha256=hashlib.sha256(plot_bytes).hexdigest(),started_UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),expected_pairs=16,expected_observations=256,completed=[],already_rendered_pair='r3-short',new_simulation_performed=False,all_visual_acceptance_complete=False)
def save():
 tmp=progress.with_name(progress.name+'.pending');tmp.write_text(json.dumps(state,indent=2)+'\n');os.replace(tmp,progress)
save()
try:
 for r in range(8):
  for period in ['long','short']:
   pair=f'r{r}-{period}'
   if pair=='r3-short':continue
   g=out/'pairs'/(pair+'-fj17');assert not g.exists();g.mkdir(parents=True);names=[pair+'-reset',pair+'-preserve'];selected=[row for row in projection['source_bindings']if row['case']in names];selected.sort(key=lambda row:('preserve'in row['case'],row['index']));assert len(selected)==16;rows=[]
   for binding in selected:
    src=out/'restored'/binding['path'];record=file_record(src);assert record['sha256']==binding['sha256']and record['size']==binding['bytes'];dest=g/'observations'/binding['case']/src.name;dest.parent.mkdir(parents=True,exist_ok=True);dest.hardlink_to(src);o=json.loads(src.read_bytes());rows.append(dict(id='branch32-'+binding['case']+'-'+str(binding['index']),case_id='branch32-'+binding['case'],response=binding['classification'],title='Общая ветвь: '+physical_trial_title(o),trial_id=o['trial_id'],sample_id=o['sample_id'],model_revision=o['model_before'],reset_policy=o['reset_policy'],primary=projection['original_primary'],observation=dict(path=dest.relative_to(g).as_posix(),bytes=binding['bytes'],sha256=binding['sha256'])))
   spec=dict(kind='timelearner_scientific_trial_figure_sources',schema_version=1,trials=rows);(g/'scientific-figure-sources.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');(g/'primary-source-bindings.json').write_text(json.dumps(dict(original_primary_catalog=projection['original_primary_catalog'],original_primary=projection['original_primary'],original_bundle=projection['original_bundle'],source_bindings=selected),indent=2)+'\n');shutil.copyfile(out/'projection-catalog.json',g/'projection-catalog.json');(g/'plot_algorithm_trials.py').write_bytes(plot_bytes);shutil.copyfile(Path(__file__),g/'batch-renderer.py');state['active_pair']=pair;save();result=render(g/'scientific-figure-sources.json',g/'scientific-figures');assert len(result['figures'])==16;state['completed'].append(dict(pair=pair,source_observations=16,PNG_generated=32,SVG_generated=32,visually_reviewed=False,manifest=file_record(g/'scientific-figures/manifest.json')));save()
 assert len(state['completed'])==15;state.pop('active_pair',None);state['execution']='completed';state['finished_UTC']=datetime.datetime.now(datetime.timezone.utc).isoformat();state['all32_cases_rendered']=True;state['total_PNG_generated_including_prior_pair']=512;save();links=[]
 for r in range(8):
  for period in ['long','short']:
   pair=f'r{r}-{period}';folder=pair+'-fj12'if pair=='r3-short'else pair+'-fj17';links.append('<li><a href="pairs/'+folder+'/scientific-figures/index.html">'+html.escape(pair)+'</a></li>')
 (out/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>Временные реакции нейрона с общей ветвью</title><h1>Реакции при разных порядке, интервале и сбросе</h1><p>32 условия, 256 наблюдений. Каждая ссылка открывает парное сравнение со сбросом и сохранением динамики. Визуальная приёмка всех изображений продолжается.</p><ul>'+''.join(links)+'</ul>',encoding='utf-8');assert source_file.read_bytes()==plot_bytes;print(json.dumps(dict(all32_cases_rendered=True,observations=256,PNG_generated=512,visual_acceptance_complete=False,new_simulation=False)))
except BaseException as exc:
 state['execution']='failed';state['exception']=dict(reason=str(exc),traceback=traceback.format_exc());save();raise
