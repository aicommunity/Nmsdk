from pathlib import Path
import importlib.util,json,os,shutil,subprocess,sys,traceback
sys.dont_write_bytecode=True;os.environ['PYTHONDONTWRITEBYTECODE']='1';os.environ['GIT_NO_LAZY_FETCH']='1'
c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);out.mkdir();sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.external_archive import store
def write(p,v):
 with p.open('x',encoding='utf8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
registry=lease=None
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 assert file_record(c/'native_runtime_archive.py')['sha256']==q['module_sha256']
 actor=Path(q['actor']);before=_source_snapshot(actor,q['actor_commit']);write(out/'source-before.json',before)
 nas=Path(q['archive_root']);assert json.loads((nas/'archive.root.json').read_bytes())['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive'
 assert shutil.disk_usage(out).free>=1024**3+8*1024**2 and shutil.disk_usage(nas).free>=16*1024**3+q['maximum_unique_bytes']
 from Scripts.StructTrain.TimeLearner.resource_reservations import coalesce_resource_requests
 runtime_inputs={Path(p)for p in q['runtime_paths'].values()};read_roots={p.parent for p in runtime_inputs}
 for p in runtime_inputs:
  r=json.loads(p.read_bytes());read_roots.update([Path(r['executable']['path']).parent,Path(r['build_flags']['NMSDK_RESOURCE_ROOT']).parent])
 resources=coalesce_resource_requests([dict(path=str(p),access=a)for p,a in[(actor,'read'),(c,'read'),(out,'write'),*[(p,'read')for p in read_roots]]])
 global_registry=Reservations.open_existing(Path(q['registry']));global_policy=global_registry.inspect()
 assert global_policy['reserved']['memory_bytes']+1024**3<=global_policy['capacity']['memory_bytes'],'archive_copy_global_memory_budget'
 available=int(next(line.split()[1]for line in Path('/proc/meminfo').read_text().splitlines()if line.startswith('MemAvailable:')))*1024
 assert available>=1280*1024**2,'archive_copy_physical_memory_budget'
 write(out/'global-resource-admission.json',dict(model_pool_unchanged=True,model_pool_capacity=global_policy['capacity'],model_pool_reserved=global_policy['reserved'],auxiliary_memory_ceiling=1024**3,physical_available_bytes=available,role='Single bounded file transfer; no model, compiler or test process is started'))
 io_database=Path(q['io_registry'])
 registry=Reservations.open_existing(io_database)if io_database.exists()else Reservations(io_database,capacity=dict(slots=1,memory_bytes=1024**3,disk_bytes=8*1024**2))
 assert registry.capacity==dict(slots=1,memory_bytes=1024**3,disk_bytes=8*1024**2)
 lease=registry.reserve(q['job_id'],resources,ttl_seconds=1800,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=8*1024**2));write(out/'reservation.json',lease)
 spec=importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.native_runtime_archive',c/'native_runtime_archive.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 archive=module.export_runtimes(q['runtime_paths'],nas,maximum_unique_bytes=q['maximum_unique_bytes'])
 assert _source_snapshot(actor,q['actor_commit'])==before;write(out/'source-after.json',before)
 archive['exporter_source']=q['source'];archive['export_controls_commit']=subprocess.check_output(['git','-C',str(c),'rev-parse','HEAD']).decode().strip();target=nas/q['catalog'];assert not target.exists();target.parent.mkdir(parents=True,exist_ok=True);write(target,archive)
 write(out/'terminal.json',dict(execution='completed',validity='valid',catalog_path=str(target),catalog=store(target,nas),unique_files=len(archive['files']),unique_bytes=archive['unique_bytes'],original_runtimes_and_sources_unchanged=True,relocated_runtime_admitted=False,new_Train=False,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
finally:
 if lease is not None:registry.release(lease['token'],note='Read-only runtime export finished; no native model or compiler executed')
