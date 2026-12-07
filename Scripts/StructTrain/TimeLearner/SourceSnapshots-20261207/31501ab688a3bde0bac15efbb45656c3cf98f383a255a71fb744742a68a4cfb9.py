from pathlib import Path
import os,sys,json,subprocess,hashlib,shutil,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());source=Path(q['source']);sys.path.insert(0,str(source));out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,create_native_bundle,ALIAS_ADAPTER
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data

def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));before=_source_snapshot(source,q['source_commit']);write(out/'source-before.json',before);nas=Path(q['archive']);assert load(nas/'archive.root.json')['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive';ref=q['primary'];raw=(nas/ref['relative_path']).read_bytes();assert(len(raw),hashlib.sha256(raw).hexdigest())==(ref['bytes'],ref['sha256']);cat=json.loads(raw);assert cat['members']==975 and cat['analysis']['observations']==128 and len(cat['analysis']['rows'])==16;assert shutil.disk_usage(out).free>16*1024**3+cat['expanded_bytes'];package=out/'package';package.mkdir()
 for name in ['bundle.json','primary.tar.xz']:shutil.copyfile(resolve(cat['objects'][name],nas),package/name)
 restoration=restore_native_bundle(package/'bundle.json',out/'restored',compatibility=ALIAS_ADAPTER);assert restoration['archive_members_verified']==975;write(out/'restoration.json',restoration);r=out/'restored';assert load(r/'publisher/analysis.json')==cat['analysis'];assert load(r/'publisher/source-before.json')==load(r/'publisher/source-after.json');controls=[]
 for row in cat['analysis']['controls']:
  role=row['role'];scratch=out/(role+'-controls.git');subprocess.run(['git','init','--bare',str(scratch)],check=True,capture_output=True);subprocess.run(['git','-C',str(scratch),'fetch',str(r/'control-bundles'/(role+'.bundle')),'HEAD:refs/heads/verified'],check=True,capture_output=True);assert subprocess.check_output(['git','-C',str(scratch),'rev-parse','verified']).decode().strip()==row['commit']
  for name in subprocess.check_output(['git','-C',str(scratch),'ls-tree','-r','--name-only','verified']).decode().splitlines():assert(r/'controls'/role/name).read_bytes()==subprocess.check_output(['git','-C',str(scratch),'show','verified:'+name])
  controls.append(row)
 request=load(r/'controls/publisher/request.json');record=load(r/'source-runs/remainder/source-file-records.json')[request['model_path']];model_path=r/'declared-inputs'/(record['sha256']+'-'+Path(request['model_path']).name);b=model_path.read_bytes();assert(len(b),hashlib.sha256(b).hexdigest())==(record['size'],record['sha256']);model=json.loads(b);assert model['model_revision']==cat['analysis']['source_model_revision'];assert audit_physical_model_data(model,frozen=True)['effective_threshold']==cat['analysis']['fixed_threshold'];rows=[];events=[];maps=[]
 for row in cat['analysis']['rows']:
  native=r/row['relative_native'];case_dir=native.parent.parent;role=row['source_role'];assert role in('original','remainder');assert row['relative_native']=='source-runs/'+role+'/'+row['case']+'/run/native';records=load(native.parent/'process/loaded-files.json');assert records
  for a in records:
   b=(r/'source-runs'/role/'actual-native-loaded-bytes'/a['sha256']).read_bytes();assert(len(b),hashlib.sha256(b).hexdigest())==(a['size'],a['sha256'])
  maps.append(dict(case=row['case'],files=len(records)))
  if q['mode']=='reader':
   audit=audit_execution('physical-model-evaluate',native,load(case_dir/'job.json'),(model,));assert audit['frozen_model_verified']and audit['metrics']['pooled_counts']==row['counts'];write(out/(row['case']+'-audit.json'),audit)
  rows.append(row)
  for i in range(8):
   obs=load(native/('trial-'+str(i)+'.json'));assert obs['complete']and not obs['censored'];events.append(dict(case=row['case'],index=i,trial_id=obs['trial_id'],sample_id=obs['sample_id'],label=obs['label'],relative_stimulus_times=obs['relative_stimulus_times'],relative_spike_times=obs['relative_spike_times'],early_output=any(t<obs['relative_stimulus_times'][-1]for t in obs['relative_spike_times'])))
  write(out/'progress.json',dict(cases=len(rows),total_cases=16,observations=len(events)))
 for a in load(r/'publisher/publisher-loaded-files.json'):
  b=(r/'actual-publisher-loaded-bytes'/a['sha256']).read_bytes();assert(len(b),hashlib.sha256(b).hexdigest())==(a['size'],a['sha256'])
 assert len(events)==128 and len({e['trial_id']for e in events})==128;write(out/'actual-events.json',events)
 for role in ['original','remainder']:
  assert load(r/'source-runs'/role/'source-before.json')==load(r/'source-runs'/role/'source-after.json')if(r/'source-runs'/role/'source-after.json').exists()else role=='original'
 figures=dict(PNG=0,SVG=0)
 if q['mode']=='gallery':
  import matplotlib;matplotlib.use('Agg')
  from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
  from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
  plan=dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=[dict(id=row['case'],scale_group='all-positions',title_mode='pattern',native_directory=str(r/row['relative_native']),bundle=file_record(package/'bundle.json'),primary=cat['objects']['primary.tar.xz'],primary_member_prefix=row['relative_native'],source_catalog=ref)for row in rows]);write(out/'gallery-plan.json',plan);prepared=prepare(out/'gallery-plan.json',out/'prepared');assert prepared['observations']==128 and all(next(row for row in rows if row['case']==case['id'])['counts']==case['counts']for case in prepared['cases']);write(out/'prepared-result.json',prepared);rendered=render(out/'prepared/sources.json',out/'report');write(out/'render-result.json',rendered);figures=dict(PNG=len(list((out/'report').rglob('*.png'))),SVG=len(list((out/'report').rglob('*.svg'))));assert figures==dict(PNG=256,SVG=256)
 result=dict(kind='Classic_all_target_positions128_'+q['mode'],schema_version=1,source_primary=ref,all_primary_members_restored=975,native_observations=128,rows=rows,events_file='actual-events.json',controls_Git_verified=controls,actual_native_loaded_sets_verified=maps,actual_publisher_loaded_bytes_verified=True,source_model_revision=model['model_revision'],fixed_threshold=cat['analysis']['fixed_threshold'],figures=figures,full_production_audits_performed=True,visual_review_complete=False,original_closed_ownership_not_reattested=True,new_Train=False,new_calibration=False,new_native_calculation=False,scientific_verdict=None);write(out/'analysis.json',result);assert _source_snapshot(source,q['source_commit'])==before;write(out/'source-after.json',before);loaded=loaded_process_files(os.getpid(),Path(sys.executable));write(out/'reader-loaded-files.json',loaded);folder=out/'reader-loaded-bytes';folder.mkdir()
 for a in loaded:
  assert file_record(Path(a['path']))==a;p=folder/a['sha256']
  if not p.exists():shutil.copyfile(a['path'],p)
  b=p.read_bytes();assert(len(b),hashlib.sha256(b).hexdigest())==(a['size'],a['sha256'])
 files={p.relative_to(out).as_posix():p for p in out.rglob('*')if p.is_file()and p.name!='worker.log'and not any(a in ['package','restored']or a.endswith('.git')for a in p.relative_to(out).parts)}
 for name in ['.gitattributes','worker.py','request.json']:files['controls/'+name]=c/name
 bundle=out/'controls.bundle';subprocess.run(['git','-C',str(c),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True);files['controls.bundle']=bundle;packed=create_native_bundle(files,out/'evidence',dictionary_bytes=8*1024**2,deduplicate_content=True);catalog=dict(kind=result['kind']+'_evidence',schema_version=1,objects={n:store(out/'evidence'/n,nas)for n in ['bundle.json','primary.tar.xz']},members=len(packed['members']),analysis=result,source_primary=ref,controls_commit=subprocess.check_output(['git','-C',str(c),'rev-parse','HEAD']).decode().strip(),independent_or_visual_acceptance_pending=True,scientific_verdict=None);target=nas/q['catalog'];assert not target.exists();raw=(json.dumps(catalog,indent=2)+'\n').encode();target.write_bytes(raw);assert target.read_bytes()==raw;write(out/'terminal.json',dict(execution='completed',validity='valid',catalog=dict(path=str(target),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),observations=128,figures=figures,members=len(packed['members'])))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
