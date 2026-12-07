from pathlib import Path
import os, sys, json, subprocess, hashlib, shutil, traceback
sys.dont_write_bytecode = True
c = Path(__file__).resolve().parent
base = Path('/home/user/Nmsdk-experiments')
source = Path('/home/user/Nmsdk-operators/shared-sdk-recognition-fr555')
sys.path.insert(0, str(source))
out = base / 'Classic-cap24-1274-independent-fr685'
out.mkdir()
from Scripts.StructTrain.TimeLearner.runtime import file_record, loaded_process_files
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution, audit_run_manifest
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store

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
        p = folder / r['sha256']
        if not p.exists():
            shutil.copyfile(r['path'], p)
        actual = file_record(p)
        assert (actual['size'], actual['sha256']) == (r['size'], r['sha256'])
    write(out / (label + '-loaded-files.json'), rows)
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.physical_data_projection import project_file
import gc
q=load(c/'request.json')
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));before=_source_snapshot(source,'122b27b51655941d36198d78d5a7ff0aba80840e');write(out/'source-before.json',before);capture('before');nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');assert load(nas/'archive.root.json')['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive';ref=q['source_catalog'];path=nas/ref['relative_path'];raw=path.read_bytes();assert(len(raw),hashlib.sha256(raw).hexdigest())==(ref['bytes'],ref['sha256']);catalog=json.loads(raw);assert catalog['members']==1274;assert shutil.disk_usage(out).free>32*1024**3+catalog['expanded_bytes']+512*1024**2;folder=out/'package';folder.mkdir()
 for name in ['bundle.json','primary.tar.xz']:shutil.copyfile(resolve(catalog['objects'][name],nas),folder/name)
 restored=restore_native_bundle(folder/'bundle.json',out/'restored',compatibility=RETAIN_ALIASES);assert restored['archive_members_verified']==1274;write(out/'restoration.json',restored);root=out/'restored';native=root/'training/train/native';job=load(native/'job.json');execution=load(native/'execution.json');assert job['sha256']==execution['job_sha256']==q['job_sha256'];assert execution['training_outcome']=='budget_exhausted'and execution['completed_boundary']is False;package=native/execution['package_path'];package_record=file_record(package);assert(package_record['size'],package_record['sha256'])==(801385236,'e2c5e6cdadb2c869f7e7de90390d23e99062cc65771a1ab882bfb392bc838038');assert load(root/'audit/source-before.json')==load(root/'audit/source-after.json');audit=audit_execution('train',native,job);write(out/'full-primary-audit.json',audit);saved=load(root/'audit/full-primary-audit.json');assert audit==saved;assert audit['training_outcome']=='budget_exhausted'and audit['completed_boundary']is False and audit['evaluation_verdict']is None;del saved;gc.collect();projection=project_file(package,out/'physical-model-DATA.json',expected_bytes=package_record['size'],expected_sha256=package_record['sha256'],maximum_source_bytes=4*1024**3,maximum_output_bytes=128*1024**2);assert projection['model_revision']==q['model_revision'];model_record=file_record(out/'physical-model-DATA.json');assert(model_record['size'],model_record['sha256'])==(20163211,'1e0336fff5ed2d05fe65e898cbd2bd011d8f04669e63698bb6017583ea12d175');assert(out/'physical-model-DATA.json').read_bytes()==(root/'audit/physical-model-DATA.json').read_bytes();write(out/'physical-projection.json',projection);verified=[]
 for role,path,folder,expected in [('native',root/'training/train/process/loaded-files.json',root/'actual-native-loaded-bytes',47),('audit',root/'audit/process/loaded-files.json',root/'actual-audit-loaded-bytes',41)]:
  records=load(path);assert len(records)==expected
  for record in records:
   actual=file_record(folder/record['sha256']);assert(actual['size'],actual['sha256'])==(record['size'],record['sha256'])
  verified.append(dict(role=role,records=expected,all_actual_loaded_bytes_verified=True))
 controls=[]
 for role in ['training','audit','publisher']:
  scratch=out/(role+'-controls.git');subprocess.run(['git','init','--bare',str(scratch)],check=True,capture_output=True);subprocess.run(['git','-C',str(scratch),'fetch',str(root/'control-bundles'/(role+'.bundle')),'HEAD:refs/heads/accepted'],check=True,capture_output=True);commit=subprocess.check_output(['git','-C',str(scratch),'rev-parse','accepted']).decode().strip();names=subprocess.check_output(['git','-C',str(scratch),'ls-tree','-r','--name-only','accepted']).decode().splitlines()
  for name in names:assert(root/'controls'/role/name).read_bytes()==subprocess.check_output(['git','-C',str(scratch),'show','accepted:'+name])
  controls.append(dict(role=role,commit=commit,files=len(names),all_bytes_verified=True))
 assert file_record(package)==package_record and _source_snapshot(source,'122b27b51655941d36198d78d5a7ff0aba80840e')==before;write(out/'source-after.json',before);capture('after');assert shutil.disk_usage(out).free>32*1024**3;result=dict(kind='actual_Classic_cap24_complete_primary_independent_readback',schema_version=1,source_catalog=ref,primary_members=1274,full_production_audit_matches_original=True,physical_projection_bytes_equal=True,model_revision=q['model_revision'],source_package=package_record,training_outcome='budget_exhausted',completed_boundary=False,loaded_file_sets=verified,controls_Git_verified=controls,native_import_verified_by_this_reader=False,classification_performed=False,new_Train=False,new_calibration=False,original_closed_native_process_ownership_not_reattested=True,auxiliary_final_publisher_loaded_map=catalog['auxiliary_final_publisher_loaded_map'],scientific_verdict=None);write(out/'analysis.json',result);files={path.relative_to(out).as_posix():path for path in out.rglob('*')if path.is_file()and not any(part in ['package','restored']or part.endswith('.git')for part in path.relative_to(out).parts)}
 for name in ['.gitattributes','worker.py','request.json']:files['controls/'+name]=c/name
 bundle=out/'controls.bundle';subprocess.run(['git','-C',str(c),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True);files['controls.bundle']=bundle;packed=create_native_bundle(files,out/'evidence',dictionary_bytes=8*1024**2,deduplicate_content=True);record=dict(kind='Classic_cap24_1274_independent_reader_evidence',schema_version=1,objects={name:store(out/'evidence'/name,nas)for name in ['bundle.json','primary.tar.xz']},members=len(packed['members']),analysis=result,reader_controls_commit=subprocess.check_output(['git','-C',str(c),'rev-parse','HEAD']).decode().strip(),reader_loaded_maps_and_bytes_retained=True,acceptance_pending=True,scientific_verdict=None);target=nas/'experiments/2026-11-28/Classic-cap24-1274-independent-fr685.json';assert not target.exists();raw=(json.dumps(record,indent=2)+'\n').encode();target.write_bytes(raw);assert target.read_bytes()==raw;write(out/'terminal.json',dict(execution='completed',validity='valid',catalog=dict(path=str(target),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),primary_members=1274,new_native_calculation=False))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
