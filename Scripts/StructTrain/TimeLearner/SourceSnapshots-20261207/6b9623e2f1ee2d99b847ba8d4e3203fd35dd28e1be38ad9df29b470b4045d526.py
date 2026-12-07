from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log;source=Path('/home/user/timelearner-refactor/operators/linux-recognition-owner-fr475');sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.artifact_bundle import verify_pipeline_archive
from Scripts.StructTrain.TimeLearner.portable_primary import ALIAS_ADAPTER,create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
registry=lease=None
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 before=_source_snapshot(source,'feb18fe2f17bc4616938a0187b848607ed58a7dc');write(out/'source-before.json',before)
 assert shutil.disk_usage(out).free>4*1024**3+256*1024**2
 registry=Reservations.open_existing(Path('/home/user/timelearner-refactor/resource-reservations.sqlite3'));lease=registry.reserve('Elder-Classic-Rs-inventory-fr872',[dict(path=str(p),access=a)for p,a in[(source,'read'),(c,'read'),(out,'write')]],ttl_seconds=1800,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=256*1024**2));write(out/'reservation.json',lease)
 nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');assert json.loads((nas/'archive.root.json').read_bytes())['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive'
 inputs=out/'inputs';inputs.mkdir();catalog_raw=(nas/q['catalog_object']).read_bytes();assert(len(catalog_raw),hashlib.sha256(catalog_raw).hexdigest())==(5322,'b513f58925d1aadf63934eeb8aa5eed1295faa646d5d2d1aaa3d41edaf2a5835');(inputs/'catalog.json').write_bytes(catalog_raw);catalog=json.loads(catalog_raw)
 for name,record in catalog['objects'].items():
  assert Path(name).name==name
  p=nas/record['object'];target=inputs/name;shutil.copyfile(p,target);r=file_record(target);assert(r['size'],r['sha256'])==(record['bytes'],record['sha256'])
 bundle=json.loads((inputs/'bundle.json').read_bytes());assert len(bundle['members'])==1621
 proof=verify_pipeline_archive(inputs/'primary.tar.xz',bundle,maximum_bytes=4*1024**3,compatibility=ALIAS_ADAPTER);assert proof['archive_members_verified']==1621
 write(out/'inventory-proof.json',proof)
 assert _source_snapshot(source,'feb18fe2f17bc4616938a0187b848607ed58a7dc')==before;write(out/'source-after.json',before)
 files={}
 for name in ['owner.json','source-before.json','source-after.json','inventory-proof.json']:files[name]=out/name
 loaded=loaded_process_files(os.getpid(),Path(sys.executable));write(out/'loaded-files.json',loaded);files['loaded-files.json']=out/'loaded-files.json'
 for r in loaded:
  p=Path(r['path']);assert file_record(p)==r;files['actual-reader-loaded-bytes/'+r['sha256']]=p
 for name in subprocess.check_output(['git','-C',str(c),'ls-tree','-r','--name-only','HEAD']).decode().splitlines():assert(c/name).read_bytes()==subprocess.check_output(['git','-C',str(c),'show','HEAD:'+name]);files['controls/'+name]=c/name
 controls_bundle=out/'controls.bundle';subprocess.run(['git','-C',str(c),'bundle','create',str(controls_bundle),'HEAD'],check=True,capture_output=True);subprocess.run(['git','-C',str(c),'bundle','verify',str(controls_bundle)],check=True,capture_output=True);files['controls.bundle']=controls_bundle
 packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True)
 result=dict(kind='Elder_Classic_Rs_complete_archive_inventory_readback',schema_version=1,source_catalog=q['catalog_object'],source_catalog_sha256=hashlib.sha256(catalog_raw).hexdigest(),all_primary_member_bytes_and_run_inventories_checked=1621,proof=proof,objects={name:store(out/'packed'/name,nas)for name in ['bundle.json','primary.tar.xz']},source_commit='feb18fe2f17bc4616938a0187b848607ed58a7dc',controls_commit=subprocess.check_output(['git','-C',str(c),'rev-parse','HEAD']).decode().strip(),full_numerical_model_or_search_audit_repeated=False,classification_performed=False,new_Train=False,whole_stage_accepted=False,scientific_verdict=None)
 local=out/'catalog.json';write(local,result);ref=store(local,nas);target=nas/'experiments/2026-11-28/Elder-Classic-Rs-inventory-fr872.json';assert not target.exists();target.write_bytes(local.read_bytes());assert target.read_bytes()==local.read_bytes()
 write(out/'terminal.json',dict(execution='completed',validity='valid',catalog_reference=ref,all_primary_members_verified=1621,full_numerical_model_or_search_audit_repeated=False,new_Train=False,scientific_verdict=None))
except BaseException as error:write(out/'failure.json',dict(error=str(error),traceback=traceback.format_exc(),scientific_verdict=None));raise
finally:
 if lease is not None:registry.release(lease['token'],note='Streaming complete archived bytes/inventories only; no source model audit or scientific verdict inferred')
