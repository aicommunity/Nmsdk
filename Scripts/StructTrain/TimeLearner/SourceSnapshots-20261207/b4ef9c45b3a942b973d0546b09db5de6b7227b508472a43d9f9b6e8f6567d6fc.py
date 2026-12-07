from pathlib import Path,PurePosixPath
import hashlib,json,os,shutil,signal,sys,threading,time,traceback
sys.dont_write_bytecode=True
q=json.loads(Path(sys.argv[1]).read_bytes());b=Path('/home/user/Nmsdk-experiments');out=b/'readbacks'/q['job_id'];c=b/'requests'/q['job_id']
assert q['kind']=='timelearner_archived_Elder_frozen_gallery' and q['schema_version']==1
assert Path(sys.argv[1]).resolve(strict=True)==c/'request.json'and not out.exists()
assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']
group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
assert group.name==q['unit']+'.service'and(group/'memory.max').read_text().strip()==str(8*1024**3)
os.environ.update(NMSDK_STRUCTTRAIN_ARCHIVE_ROOT='/mnt/disk4tb/Nmsdk-StructTrainExpArchive',
 OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',MPLCONFIGDIR=str(out/'mpl-config'))
sys.path[:0]=[q['matplotlib_libs'],q['actor']]
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.native_evidence import load,require
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
from Scripts.StructTrain.TimeLearner.plotting import plotting_runtime
archive=Path(os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']);catalogue_path=archive/q['catalogue_relative']
assert file_record(catalogue_path)==dict(path=str(catalogue_path),size=q['catalogue']['size'],sha256=q['catalogue']['sha256'])
cat=load(catalogue_path);assert cat['all_owned_native_groups_closed']and cat['terminal']['frozen_Test_complete']
assert cat['raw_bytes']<6*1024**3
assert cat['terminal']['Test_counts']==cat['terminal']['confirmation_counts']
assert cat['terminal']['Test_counts']['TP']==1 and cat['terminal']['Test_counts']['FP']==1 and cat['terminal']['Test_counts']['TN']==6
assert shutil.disk_usage(b).free>=24*1024**3
available=int(next(l.split()[1]for l in Path('/proc/meminfo').read_text().splitlines()if l.startswith('MemAvailable:')))*1024
assert available>=12*1024**3
registry=Reservations.open_existing(b/'resource-reservations.sqlite3');before=_source_snapshot(Path(q['actor']),q['actor_commit'])
lease=registry.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in
 [(Path(q['actor']),'read'),(Path(q['matplotlib_libs']),'read'),(c,'read'),(archive,'read'),(out,'write')]],
 ttl_seconds=600,demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=8*1024**3))
def write(path,value):
 with Path(path).open('x',encoding='utf8')as f:json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
out.mkdir();write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],
 unit=q['unit'],control_group=str(group),boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
write(out/'reservation.json',lease);write(out/'source-before.json',before)
stop=threading.Event();errors=[];begun=time.monotonic();volume_lease=None
def guard():
 assert not errors and time.monotonic()-begun<7200 and not(c/'cancel.request').exists()
 assert shutil.disk_usage(b).free>=16*1024**3 and _allocated_output_bytes(out)<=8*1024**3
 registry.heartbeat(lease['token'],ttl_seconds=600)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:
   errors.append(str(e));import _thread;_thread.interrupt_main();return
watcher=threading.Thread(target=watch,daemon=True);watcher.start()
try:
 write(out/'plotting-runtime.json',plotting_runtime());(out/'packet').mkdir()
 bundle=resolve(cat['primary']['bundle'],archive);shutil.copyfile(bundle,out/'packet/bundle.json')
 write(out/'packet/primary.tar.xz.archive.json',cat['primary']['primary'])
 restored=out/'restored';restore=restore_native_bundle(out/'packet/bundle.json',restored,compatibility=RETAIN_ALIASES)
 write(out/'restoration.json',restore);guard()
 prefix='Data2/frozen-test/native';bundle_record=file_record(out/'packet/bundle.json')
 native=restored/prefix;assert native.is_dir()
 plan=dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=[dict(
  id='elder-classic-rs-frozen',scale_group='elder-classic-rs-frozen',title_mode='pattern',
  context_title='Classic · фактическая модель после остановки обучения · Same-Matrix',
  native_directory=str(native),bundle=bundle_record,primary=cat['primary']['primary'],
  primary_member_prefix=prefix,source_catalog=dict(relative_path=q['catalogue_relative'],bytes=q['catalogue']['size'],sha256=q['catalogue']['sha256']))])
 write(out/'gallery-plan.json',plan)
 prepared=prepare(out/'gallery-plan.json',out/'prepared');assert prepared['observations']==8
 figures=render(out/'prepared/sources.json',out/'figures',matplotlib_libs=Path(q['matplotlib_libs']))
 assert len(figures['figures'])==8;write(out/'gallery-summary.json',prepared);guard()
 # Reproducible report cache on the shared Data2 disk. The immutable primary
 # remains in the M40 archive; this copy contains figures and their eight rows.
 data=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData');marker=load(data/'data.root.json')
 assert marker['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3'
 cache=data/'cache/timelearner'/q['job_id'];assert not cache.exists()
 volume=Reservations.open_existing(b/'resource-reservations-disk2tb.sqlite3')
 volume_lease=volume.reserve(q['job_id']+'-cache',[dict(path=str(cache),access='write')],ttl_seconds=600,demands=dict(disk_bytes=512*1024**2))
 assert shutil.disk_usage(data).free>=16*1024**3+512*1024**2
 cache.mkdir()
 for folder in ['prepared','figures']:shutil.copytree(out/folder,cache/folder)
 for name in ['gallery-plan.json','gallery-summary.json','plotting-runtime.json','restoration.json']:shutil.copyfile(out/name,cache/name)
 shutil.copyfile(c/'request.json',cache/'producer-request.json');shutil.copyfile(c/'worker.py',cache/'producer.py')
 wheelroot=Path(q['matplotlib_libs']).parent;shutil.copytree(wheelroot/'wheels',cache/'renderer-wheels')
 shutil.copyfile(wheelroot/'wheel-records.json',cache/'renderer-wheel-records.json')
 assert _allocated_output_bytes(cache)<=512*1024**2
 rows={p.relative_to(cache).as_posix():file_record(p)for p in cache.rglob('*')if p.is_file()}
 write(out/'cache-files.json',rows)
 after=_source_snapshot(Path(q['actor']),q['actor_commit']);assert after==before
 write(out/'source-after.json',after);guard()
 terminal=dict(execution='completed',validity='all8_primary_observations_audited_and_rendered',
  catalogue=q['catalogue'],counts=cat['terminal']['Test_counts'],source_Train_outcome='budget_exhausted',
  protocol='historical_same_matrix',training_certificate_transferred=False,observations=8,
  primary_members_verified=len(load(out/'packet/bundle.json')['members']),
  cache=str(cache),html_viewer=str(cache/'figures/index.html'),cache_files=file_record(out/'cache-files.json'),
  visual_review_complete=False,source_unchanged=True,new_model_calls=0,scientific_verdict=None)
 write(out/'terminal.json',terminal);write(cache/'generation.json',terminal)
 volume.release(volume_lease['token'],note='Derived readable report cache complete; unique primary stays immutable in canonical M40 archive.');volume_lease=None
except BaseException as error:
 write(out/'failure.json',dict(reason=str(error),traceback=traceback.format_exc(),new_model_calls=0,source_archive_unchanged=True));raise
finally:
 stop.set();watcher.join(15)
 # No native processes are launched; source snapshot Git helpers return before
 # this point. A failed cache retains its volume lease for explicit recovery.
 registry.release(lease['token'],note='Independent restoration and figure renderer closed; no native model execution.')
