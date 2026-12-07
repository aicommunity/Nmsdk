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
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));assert shutil.disk_usage('/').free>40*1024**3;before=_source_snapshot(source,q['source_commit']);write(out/'source-before.json',before);capture('before');nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');ref=q['catalog'];path=nas/ref['relative_path'];raw=path.read_bytes();assert(len(raw),hashlib.sha256(raw).hexdigest())==(ref['bytes'],ref['sha256']);catalog=json.loads(raw);assert catalog['members']==4805 and catalog['tests']==catalog['passed']==436 and catalog['failed']==0;folder=out/'package';folder.mkdir()
 for name in ['bundle.json','primary.tar.xz']:shutil.copyfile(resolve(catalog['objects'][name],nas),folder/name)
 restoration=restore_native_bundle(folder/'bundle.json',out/'restored',compatibility=RETAIN_ALIASES);assert restoration['archive_members_verified']==4805;write(out/'restoration.json',restoration);root=out/'restored';rows=[];evidence=out/'counters';evidence.mkdir()
 for path in sorted(root.rglob('*.revision_reads.json')):
  z=load(path);assert z['schema_version']==1 and z['kind']=='native_probe_revision_reads'and z['scope']=='first_probe'and z['scientific_training_result']is False
  for key in ['native_ticks','sampled_frames','wall_seconds','tick_revision_reads','full_boundary_reads','observer_full_reads','observer_cache_hits']:assert type(z[key])in(int,float)and z[key]>=0
  target=evidence/(str(len(rows))+'.json');shutil.copyfile(path,target);rows.append(dict(member=path.relative_to(root).as_posix(),counter=file_record(target),**z))
 assert rows;write(out/'all-dynamic-counter-rows.json',rows);grouped={}
 for row in rows:grouped.setdefault(row['storage_profile'],{})[row['revision_provider']]=row
 pairs=[]
 for profile,providers in grouped.items():
  if set(providers)!={'typed','full'}:continue
  typed=providers['typed'];full=providers['full'];assert typed['native_ticks']==full['native_ticks']and typed['sampled_frames']==full['sampled_frames']and typed['tick_revision_reads']==full['tick_revision_reads'];assert typed['observer_cache_hits']>0;assert typed['observer_full_reads']+typed['observer_cache_hits']==typed['tick_revision_reads'];assert full['observer_full_reads']==full['observer_cache_hits']==0
  pairs.append(dict(storage_profile=profile,native_ticks=typed['native_ticks'],sampled_frames=typed['sampled_frames'],tick_revision_reads=typed['tick_revision_reads'],typed_full_reads=typed['observer_full_reads'],typed_cache_hits=typed['observer_cache_hits'],typed_full_boundary_reads=typed['full_boundary_reads'],full_provider_boundary_reads=full['full_boundary_reads'],typed_wall_seconds=typed['wall_seconds'],full_provider_wall_seconds=full['wall_seconds'],typed_counter=typed['counter'],full_counter=full['counter']))
 assert pairs;result=dict(kind='actual_native_dynamics_revision_read_analysis',schema_version=1,source_catalog=ref,all_original_4805_members_verified=True,counter_rows=len(rows),paired_providers=len(pairs),pairs=pairs,new_native_calculation=False,new_Train=False,scope='first completed native probe in already archived integration fixtures; not current trained large graph',wall_times_are_observations_not_controlled_speedup_estimates=True,current_live_Train_not_profiled=True,scientific_training_result=False,scientific_verdict=None);write(out/'analysis.json',result);assert _source_snapshot(source,q['source_commit'])==before;write(out/'source-after.json',before);capture('after');assert shutil.disk_usage('/').free>33*1024**3;files={path.relative_to(out).as_posix():path for path in out.rglob('*')if path.is_file()and path!=out/'worker.log'and not any(part in ['package','restored']for part in path.relative_to(out).parts)}
 for name in ['.gitattributes','worker.py','request.json']:files['controls/'+name]=c/name
 bundle=out/'controls.bundle';subprocess.run(['git','-C',str(c),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True);files['controls.bundle']=bundle;packed=create_native_bundle(files,out/'evidence',dictionary_bytes=8*1024**2,deduplicate_content=True);published=dict(kind='native_dynamic_revision_counter_analysis_evidence',schema_version=1,objects={name:store(out/'evidence'/name,nas)for name in ['bundle.json','primary.tar.xz']},members=len(packed['members']),analysis=result,reader_controls_commit=subprocess.check_output(['git','-C',str(c),'rev-parse','HEAD']).decode().strip(),reader_loaded_maps_and_bytes_retained=True,independent_readback_pending=True,scientific_verdict=None);target=nas/'experiments/2026-11-28/Native-dynamic-revision-read-analysis-fr686.json';assert not target.exists();raw=(json.dumps(published,indent=2)+'\n').encode();target.write_bytes(raw);assert target.read_bytes()==raw;write(out/'terminal.json',dict(execution='completed',validity='valid',catalog=dict(path=str(target),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),counter_rows=len(rows),paired_providers=len(pairs),new_native_calculation=False))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
