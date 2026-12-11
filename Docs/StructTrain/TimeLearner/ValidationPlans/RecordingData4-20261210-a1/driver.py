import sys,os,json,threading,shutil,traceback
from pathlib import Path
actor=Path('/home/user/Nmsdk-experiments/operators/recording-a3f38462-20261210-a1')
sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.native_evidence import load,require,audit_probe
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes,_source_snapshot
from Scripts.StructTrain.TimeLearner import external_archive,tree_primary_bundle

control=Path(__file__).resolve().parent;q=load(control/'request.json')
base=Path('/home/user/Nmsdk-experiments');archive=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive')
require(control==base/'controls'/q['job_id'] and file_record(Path(__file__))['sha256']==q['driver_sha256'],'recording_restore_control')
out=base/'readbacks'/q['job_id'];require(not out.exists(),'recording_restore_exists')
own=Path('/proc/self/cgroup').read_text().strip().split(':',2)[2];unit=Path(own).name
require(unit.startswith('timelearner-') and unit.endswith('.service'),'recording_restore_containment')
os.nice(10);os.sched_setaffinity(0,{max(os.sched_getaffinity(0))})
registry=Reservations.open_existing(base/'resource-reservations.sqlite3')
volume=Reservations.open_existing(base/'resource-reservations-archive-publication.sqlite3')
lease=registry.reserve(q['job_id'],[dict(path=str(control),access='read'),dict(path=str(actor),access='read'),dict(path=str(out),access='write')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=192*1024**2))
vlease=None;end=threading.Event();errors=[];thread=None
def write(name,value):
    with (out/name).open('x') as stream:json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')
def guard():
    require(_allocated_output_bytes(out)<=128*1024**2,'recording_restore_output_budget')
    for path in (base,archive):require(shutil.disk_usage(path).free>=16*1024**3,'recording_restore_disk_floor')
    registry.heartbeat(lease['token'],ttl_seconds=1200)
    if vlease is not None:volume.heartbeat(vlease['token'],ttl_seconds=1200)
def watch():
    while not end.wait(10):
        try:guard()
        except BaseException as error:
            errors.append(str(error))
            import subprocess
            subprocess.run(['systemctl','--user','kill','--kill-whom=all','--signal=SIGTERM',unit],check=True)
            return
try:
    out.mkdir();write('reservation.json',lease);guard();before=_source_snapshot(actor,q['actor_commit'])
    volume_policy=volume.inspect();require(volume_policy.get('available',{}).get('disk_bytes',0)>=16*1024**2,'recording_restore_archive_capacity')
    vlease=volume.reserve(q['job_id']+'-Data4',[dict(path=str(archive/'objects/sha256'),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=16*1024**2));write('archive-reservation.json',vlease)
    thread=threading.Thread(target=watch,daemon=True);thread.start()
    refs={}
    for name,expected in q['inputs'].items():
        source=control/'inputs'/name;observed=file_record(source)
        require(observed['size']==expected['bytes'] and observed['sha256']==expected['sha256'],'recording_restore_source_changed')
        refs[name]=external_archive.store(source,archive);guard()
    write('Data4-references.json',refs)
    volume.release(vlease['token'],note='All closed recording bundle objects published and exact SHA readback checked');vlease=None
    cache=out/'archive-cache';(cache/'bundle').mkdir(parents=True)
    for name,ref in refs.items():
        target=cache/name if name=='result.json' else cache/'bundle'/name
        external_archive.materialize(ref,target,archive)
        # Two complete stable readings of exclusively new local copies.
        first=file_record(target);second=file_record(target)
        require(first==second and first['sha256']==ref['sha256'] and first['size']==ref['bytes'],'recording_restore_copy_changed')
    restored=tree_primary_bundle.restore(cache/'result.json',out/'restored');write('restore.json',restored)
    require(restored['retained_regular_files']==529 and restored['archive_members_verified']==529,'recording_restore_inventory')
    corpus=out/'restored/corpus';migration=load(corpus/'migration.json');require(len(migration['trials'])==88,'recording_restore_trials')
    for trial in migration['trials']:
        index=str(trial['ordinal']);packet=load(corpus/'packets'/(index+'.json'))
        actual=audit_probe(packet,corpus/'converted'/index/'recording.nmrec')
        require(actual==trial['score'],'recording_restore_scientific_output_changed')
    os.environ.update(MPLCONFIGDIR=str(out/'mplconfig'),TMPDIR=str(out/'tmp'),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
    (out/'tmp').mkdir()
    from Scripts.StructTrain.TimeLearner.probe_reports import render_probe
    from Scripts.StructTrain.TimeLearner.plotting import plotting_runtime
    plotting=plotting_runtime();plots=[]
    for index,name in ((1,'Classic'),(34,'Branch')):
        folder=out/('plots-'+name)
        result=render_probe(corpus/'packets'/(str(index)+'.json'),corpus/'converted'/str(index)/'recording.nmrec',folder)
        require(not list(folder.rglob('*.csv')),'recording_restore_automatic_csv')
        plots.append(dict(ordinal=index,result=result,pngs=len(list(folder.rglob('*.png')))))
    guard();require(not errors and _source_snapshot(actor,q['actor_commit'])==before,'recording_restore_actor_changed')
    require(file_record(Path(__file__))['sha256']==q['driver_sha256'],'recording_restore_driver_changed')
    write('terminal.json',dict(kind='nmsdk_recording_Data4_restore_check',schema_version=1,execution='completed',
        references=refs,restore=restored,trials=88,samples=sum(t['conversion']['samples'] for t in migration['trials']),
        scorers_equal=True,plots=plots,plotting_runtime=plotting,monitor_errors=errors,
        native_execution=False,large_historical_corpus=False,scientific_verdict=None))
except BaseException as error:
    write('failure.json',dict(reason=str(error),traceback=traceback.format_exc(),scientific_verdict=None));raise
finally:
    end.set()
    if thread is not None:thread.join(timeout=15)
    pids=(Path('/sys/fs/cgroup')/own.lstrip('/')/'cgroup.procs').read_text().split()
    if set(map(int,pids))=={os.getpid()}:
        if vlease is not None:volume.release(vlease['token'],note='Owned recording restore work closed; unsuccessful result preserved')
        registry.release(lease['token'],note='Recording Data4 publication/restore/scorer/plot worker and synchronous children closed')
