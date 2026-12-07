from pathlib import Path
import sys,os,json,subprocess,shutil,traceback
sys.dont_write_bytecode=True
base=Path('/media/user/Data/TimeLearnerRefactor');actor=base/'source-fourth-prefix-analysis-m40-fq9';sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import physical_trial_title
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
nas=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');source=nas/'operations/timelearner/Windows8-fourth-independent-fq18/restored';out=nas/'operations/timelearner/Branch-fourth-t560-figures-fq29';out.mkdir();cache=nas/'report-cache/2026-11-26/Branch-fourth-t560-pair-fq29';cache.mkdir(parents=True);(cache/'primary').mkdir()
def write(p,v):
    with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write('\n')
try:
    write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    accepted=json.loads((nas/'experiments/2026-11-26/Branch-fourth-t560-pair-accepted-fq18.json').read_bytes());primary=accepted['objects']['primary.tar.xz'];trials=[]
    for role in ['reference-reset','reference-preserve','t560-reset','t560-preserve']:
        native=source/role/'output/native';job=json.loads((native/'job.json').read_bytes());model=job['source_model_data'];audit=audit_execution('physical-model-evaluate',native,job,(model,));assert audit['metrics']['validity']=='valid'and audit['frozen_model_verified'];write(cache/(role+'-audit.json'),audit)
        for row in audit['metrics']['trials']:
            index=row['presentation_index'];p=native/('trial-'+str(index)+'.json');target=cache/'primary'/(role+'-'+p.name);shutil.copyfile(p,target);binding=file_record(target);observation=json.loads(target.read_bytes());assert observation['complete']and not observation['censored']and observation['trial_id']==row['trial_id'];trials.append(dict(id=role+'-'+str(index),case_id='branch-fourth-common-scale',title=('Четвёртый импульс '+format(observation['relative_stimulus_times'][-1]*1000,'.8g')+' мс · ')+physical_trial_title(observation),response=row['classification'],trial_id=row['trial_id'],sample_id=row['sample_id'],model_revision=model['model_revision'],primary=primary,primary_member=role+'/output/native/'+p.name,observation=dict(path='primary/'+target.name,bytes=binding['size'],sha256=binding['sha256'])))
    write(cache/'sources.json',dict(kind='timelearner_scientific_trial_figure_sources',schema_version=1,trials=trials));del model,job,audit,observation
    with(out/'render.stdout.log').open('xb')as stdout,(out/'render.stderr.log').open('xb')as stderr:
        r=subprocess.run([str(base/'plot-venv-a1/bin/python'),'-B','-m','Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials','--sources',str(cache/'sources.json'),'--output',str(cache/'figures')],cwd=actor,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'),stdout=stdout,stderr=stderr,timeout=1800)
    assert r.returncode==0,'fourth_history_standard_render_failed';manifest=json.loads((cache/'figures/manifest.json').read_bytes());assert len(manifest['figures'])==32;assert len(list((cache/'figures').glob('*.png')))==64
    files={p.relative_to(cache).as_posix():p for p in cache.rglob('*')if p.is_file()};bundle=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);objects={n:store(out/'packed'/n,nas)for n in ['bundle.json','primary.tar.xz']};catalog=nas/'experiments/2026-11-26/Branch-fourth-t560-figures-prepared-fq29.json';record=dict(kind='timelearner_fourth_pulse_standard_figure_preparation',schema_version=1,objects=objects,members=len(bundle['members']),trials=32,PNG=64,SVG=64,cache=str(cache),viewer=str(cache/'figures/index.html'),primary_catalog='experiments/2026-11-26/Branch-fourth-t560-pair-accepted-fq18.json',shared_potential_scale_across_all4_cases=True,actual_input_and_output_events_overlaid=True,complete_windows_and_positive_views_retained=True,visual_review_complete=False,independent_figure_restoration_pending=True,scientific_verdict=None);write(catalog,record);write(out/'terminal.json',dict(execution='completed',catalog=file_record(catalog),PNG=64,visual_review_complete=False))
except BaseException as e:
    write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
