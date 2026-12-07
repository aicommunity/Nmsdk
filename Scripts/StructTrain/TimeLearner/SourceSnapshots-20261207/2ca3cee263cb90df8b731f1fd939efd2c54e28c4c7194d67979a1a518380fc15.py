from pathlib import Path
import sys, os, json, subprocess, hashlib, shutil, traceback
sys.dont_write_bytecode = True
c = Path(__file__).resolve().parent
q = json.loads((c / 'request.json').read_bytes())
source = Path('/home/user/Nmsdk')
sys.path.insert(0, str(source))
out = Path(q['output'])
out.mkdir()
log = (out / 'worker.log').open('x', buffering=1)
sys.stdout = log
sys.stderr = log
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.runtime import file_record, loaded_process_files
from Scripts.StructTrain.TimeLearner.external_archive import resolve, store
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle, RETAIN_ALIASES, create_native_bundle
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison
from Scripts.StructTrain.TimeLearner.job_source_transport import verify_envelope

def load(p):
    return json.loads(p.read_bytes())

def write(p, v):
    p.write_bytes((json.dumps(v, indent=2, allow_nan=False) + '\n').encode())

def capture(label):
    rows = loaded_process_files(os.getpid(), Path(sys.executable))
    folder = out / 'actual-reader-loaded-bytes'
    folder.mkdir(exist_ok=True)
    for r in rows:
        assert file_record(Path(r['path'])) == r
        path = folder / r['sha256']
        if not path.exists():
            shutil.copyfile(r['path'], path)
        actual = file_record(path)
        assert (actual['size'], actual['sha256']) == (r['size'], r['sha256'])
    write(out / (label + '-loaded-files.json'), rows)
from Scripts.StructTrain.TimeLearner.portable_primary import ALIAS_ADAPTER
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_run_manifest
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));assert shutil.disk_usage('/').free>40*1024**3;before=_source_snapshot(source,q['source_commit']);write(out/'source-before.json',before);capture('before');nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');assert load(nas/'archive.root.json')['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive';catalogs={};roots={}
 for role,ref in q['catalogs'].items():
  path=nas/ref['relative_path'];raw=path.read_bytes();assert len(raw)==ref['bytes']and hashlib.sha256(raw).hexdigest()==ref['sha256'];catalog=json.loads(raw);catalogs[role]=catalog;folder=out/role;folder.mkdir();package=folder/'package';package.mkdir()
  for name in ['bundle.json','primary.tar.xz']:shutil.copyfile(resolve(catalog['objects'][name],nas),package/name)
  restored=restore_native_bundle(package/'bundle.json',folder/'restored',compatibility=ALIAS_ADAPTER);assert restored['archive_members_verified']==catalog['members'];write(folder/'restoration.json',restored);roots[role]=folder/'restored';assert shutil.disk_usage('/').free>33*1024**3
 assert catalogs['primary']['members']==187;root=roots['primary'];assert load(root/'source-before.json')==load(root/'source-after.json')and load(root/'sdk-before.json')==load(root/'sdk-after.json');assert load(root/'publisher/source-before.json')==load(root/'publisher/source-after.json');model=load(root/'source-physical-model.json');assert model['model_revision']=='8d66abe56a9ce8468e3888834b32017f23fc724d70cd2cd7a33ffe678797d226';rows=[];events=[]
 for case,expected in [('control',dict(TP=1,FP=1,FN=0,TN=6)),('third-pulse',dict(TP=1,FP=0,FN=0,TN=7))]:
  run=root/case/'run';job=load(run/'native/job.json');assert audit_run_manifest(run/'run-manifest.json')['run_evidence_consistent'];audit=audit_execution('physical-model-evaluate',run/'native',job,(model,));assert audit['frozen_model_verified']and audit['metrics']['effective_threshold']==.026100997379370133 and len(audit['metrics']['trials'])==8 and all(audit['metrics']['pooled_counts'][key]==value for key,value in expected.items());write(out/(case+'-audit.json'),audit);rows.append(dict(case=case,counts=audit['metrics']['pooled_counts']));records=load(run/'process/loaded-files.json');assert len(records)==28
  for record in records:
   actual=file_record(root/'actual-native-loaded-bytes'/record['sha256']);assert(actual['size'],actual['sha256'])==(record['size'],record['sha256'])
  for i in range(8):
   trial=load(run/'native'/('trial-'+str(i)+'.json'));assert trial['complete']and trial['valid']and not trial['censored']and len(trial['samples'])==4001;assert all(t>=trial['relative_stimulus_times'][3]for t in trial['relative_spike_times'])
   if case=='third-pulse':
    expected_times=[0,.08,[.12,.16,.2,.24,.28,.32,.36,.4][i],.48];assert all(abs(a-b)<1e-9 for a,b in zip(expected_times,trial['relative_stimulus_times']));assert(trial['label']=='target')==(i==3)
   events.append(dict(case=case,index=i,label=trial['label'],stimuli=trial['relative_stimulus_times'],spikes=trial['relative_spike_times']))
 write(out/'actual-events.json',events)
 for folder in [root,root/'publisher']:
  for label in ['before','after']:
   for record in load(folder/(label+'-loaded-files.json')):
    actual=file_record(folder/'actual-reader-loaded-bytes'/record['sha256']);assert(actual['size'],actual['sha256'])==(record['size'],record['sha256'])
 controls=[]
 for role in ['producer','publisher']:
  scratch=out/(role+'-controls.git');subprocess.run(['git','init','--bare',str(scratch)],check=True,capture_output=True);subprocess.run(['git','-C',str(scratch),'fetch',str(root/'controls'/(role+'.bundle')),'HEAD:refs/heads/accepted'],check=True,capture_output=True);commit=subprocess.check_output(['git','-C',str(scratch),'rev-parse','accepted']).decode().strip();names=subprocess.check_output(['git','-C',str(scratch),'ls-tree','-r','--name-only','accepted']).decode().splitlines()
  for name in names:assert(root/'controls'/role/name).read_bytes()==subprocess.check_output(['git','-C',str(scratch),'show','accepted:'+name])
  controls.append(dict(role=role,commit=commit,files=len(names),all_bytes_verified=True))
 comparisons=load(root/'control/comparisons.json');assert len(comparisons)==8 and all(z['response_preserved']for z in comparisons);report=roots['gallery']/'report';manifest=load(report/'manifest.json');assert len(manifest['figures'])==16;images=[]
 for row in manifest['figures']:
  for record in [*row['files'],*row['positive_full_view']['files']]:
   raw=(report/record['name']).read_bytes();assert(len(raw),hashlib.sha256(raw).hexdigest())==(record['bytes'],record['sha256']);images.append(record['name'])
 assert len(images)==64 and sum(n.endswith('.png')for n in images)==32 and sum(n.endswith('.svg')for n in images)==32;assert catalogs['gallery']['source_primary']==q['catalogs']['primary'];assert _source_snapshot(source,q['source_commit'])==before;write(out/'source-after.json',before);capture('after');assert shutil.disk_usage('/').free>33*1024**3;result=dict(kind='Classic_third_pulse16_complete_independent_readback',schema_version=1,source_catalogs=q['catalogs'],primary_members=187,gallery_members=catalogs['gallery']['members'],all_declared_members_restored=True,native_observations=16,rows=rows,all_actual_input_times_checked=True,no_output_before_fourth=True,actual_native_loaded_files_per_case=28,actual_native_and_both_readers_loaded_bytes_verified=True,controls_Git_verified=controls,source_before_after_equal=True,PNG_bytes_verified=32,SVG_bytes_verified=32,original_control_comparison_records_verified=True,original_control_reference_waveforms_not_rechecked_beyond_reported_comparison=True,new_Train=False,new_calibration=False,original_closed_process_ownership_not_reattested=True,scientific_verdict=None);write(out/'analysis.json',result);files={path.relative_to(out).as_posix():path for path in out.rglob('*')if path.is_file()and path!=out/'worker.log'and not any(part in ['package','restored']or part.endswith('.git')for part in path.relative_to(out).parts)}
 for name in ['.gitattributes','worker.py','request.json']:files['controls/'+name]=c/name
 bundle=out/'controls.bundle';subprocess.run(['git','-C',str(c),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True);files['controls.bundle']=bundle;packed=create_native_bundle(files,out/'evidence',dictionary_bytes=8*1024**2,deduplicate_content=True);catalog=dict(kind='Classic_third_pulse16_full_independent_reader_evidence',schema_version=1,objects={name:store(out/'evidence'/name,nas)for name in ['bundle.json','primary.tar.xz']},members=len(packed['members']),analysis=result,reader_controls_commit=subprocess.check_output(['git','-C',str(c),'rev-parse','HEAD']).decode().strip(),reader_loaded_maps_and_bytes_retained=True,acceptance_pending=True,scientific_verdict=None);target=nas/'experiments/2026-11-28/Classic-third-pulse16-independent-fr678.json';target.parent.mkdir(exist_ok=True);assert not target.exists();raw=(json.dumps(catalog,indent=2)+'\n').encode();target.write_bytes(raw);assert target.read_bytes()==raw;write(out/'terminal.json',dict(execution='completed',validity='valid',catalog=dict(path=str(target),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),primary_members=187,new_native_computation=False))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
