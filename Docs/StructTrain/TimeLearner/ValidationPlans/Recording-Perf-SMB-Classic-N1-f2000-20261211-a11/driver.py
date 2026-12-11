import sys,os,json,time,hashlib,struct,threading,traceback,shutil,statistics
from pathlib import Path
actor=Path('/home/user/Nmsdk-experiments/operators/recording-5ea2e461-20261211-a2');sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.native_evidence import load,require
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job,audit_run_manifest,audit_execution
from Scripts.StructTrain.TimeLearner.recording_policy import default_policy,legacy_policy
from Scripts.StructTrain.TimeLearner.recording_performance import NativePerformanceCapture
from Scripts.StructTrain.TimeLearner.recording_storage_stats import measure_container
from Scripts.StructTrain.TimeLearner.artifact_context import artifact_scope
from Scripts.StructTrain.TimeLearner.trace_io import probe_rows,probe_trace_path
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,snapshot
from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes,_source_snapshot
from Scripts.StructTrain.TimeLearner.contained_process import inspect,stop
base=Path('/home/user/Nmsdk-experiments');control=Path(__file__).resolve().parent;q=load(control/'request.json')
require(control==base/'controls'/q['job_id'] and file_record(Path(__file__))['sha256']==q['driver_sha256'],'performance_driver_binding')
require(q['pairs']==5 and q['storage'] in ('local','SMB') and file_record(control/'job.json')['sha256']==q['job_file_sha256'],'performance_declaration')
sdk=Path(q['sdk']);sdk_build=Path(q['sdk_build'])
executable=Path(load(sdk_build/'executables.json')['NeuroModelerConsole']['executable']['path'])

require(load(sdk_build/'terminal.json')['full_sdk_built'],'performance_sdk_unfinished')
require(inspect(base/'controls'/sdk_build.name/'process')['all_processes_closed'],'performance_sdk_group_open')
require(load(base/'readbacks/Recording-LinuxSourceInput-20261211-a2/terminal.json')['execution']=='completed','source_input_gate_unfinished')
require(inspect(base/'controls/Recording-LinuxSourceInput-20261211-a2/process')['all_processes_closed'],'source_input_group_open')
require(load(base/'readbacks/Recording-Producers-20261211-a4/terminal.json')['execution']=='completed','producer_gate_unfinished')
output=Path(q['output']);out=base/'readbacks'/q['job_id']
require(not output.exists() and not out.exists() and output.name==q['profile'],'performance_fresh_outputs')
require(os.sched_getaffinity(0)=={3} and os.getpriority(os.PRIO_PROCESS,0)==10,'performance_scheduler_binding')
registry=Reservations.open_existing(base/'resource-reservations.sqlite3');require(not registry.managed_units,'current_schema2_main_required');volume=None;volume_lease=None
resources=[dict(path=str(p),access=a) for p,a in ((control,'read'),(actor,'read'),(sdk,'read'),(executable.parent,'write'),(out,'write'))]
# The frozen Python and C++ source roots can be identical. Equal read
# declarations share one resource; conflicting modes still reach the guard.
resources.append(dict(path=str(base/'readbacks'/q['recovery_job']),access='read'))
resources=list({(r['path'],r['access']):r for r in resources}.values())
if q['storage']=='local':
    require(output.parent==base/'jobs'/q['matrix_id'],'performance_local_path');resources.append(dict(path=str(output.parent),access='write'))
else:
    volume=Reservations.open_existing(base/'resource-reservations-archive-publication.sqlite3')
    require(volume.disk_only and volume.disk_root==Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive') and
        output.parent==volume.disk_root/'recording-R1-R4'/q['matrix_id'],'performance_SMB_scope')
    device=volume.disk_root.stat().st_dev
    device_id=str(os.major(device))+':'+str(os.minor(device))
    matches=[]
    for line in Path('/proc/self/mountinfo').read_text().splitlines():
        left,right=line.split(' - ',1);fields=left.split();provider=right.split()
        if fields[4]=='/mnt/disk4tb' and fields[2]==device_id:
            matches.append(dict(mount_id=fields[0],device=fields[2],filesystem=provider[0],source=provider[1]))
    require(len(matches)==1 and matches[0]['filesystem']=='cifs' and matches[0]['source']=='//10.245.1.17/disk4tb','performance_SMB_effective_mount')
    storage_mount=matches[0]
lease=registry.reserve(q['job_id'],resources,ttl_seconds=7200,demands=dict(slots=1,memory_bytes=3*1024**3,
    disk_bytes=1024**3 if volume is None else 128*1024**2))
end=threading.Event();errors=[];current=[None]
def write(name,value):
    with (out/name).open('x') as stream:json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')
def guard():
    while not end.wait(5):
        try:
            registry.heartbeat(lease['token'],ttl_seconds=7200)
            if volume_lease is not None:volume.heartbeat(volume_lease['token'],ttl_seconds=7200)
            require(shutil.disk_usage(base).free>=16*1024**3,'performance_local_disk_floor')
            if volume is not None:require(shutil.disk_usage(volume.disk_root).free>=32*1024**3,'performance_SMB_disk_floor')
            require(_allocated_output_bytes(output)<=448*1024**2 and _allocated_output_bytes(out)<=32*1024**2,'performance_output_budget')
        except BaseException as error:
            errors.append(str(error));p=current[0]
            if p is not None and (p/'contained/request.json').exists():stop(p/'contained')
            return
policy=dict(kind='timelearner_native_process_policy',schema_version=3,backend='bound_cgroup',memory_bytes=2*1024**3,tasks=64,cooperative_capture=True,scheduling=q['scheduling'])
def primary(native):
    with artifact_scope(native):
        packet=load(native/'probe_trial_1.json');rows=iter(probe_rows(probe_trace_path(native/'probe_trial_1.json'),packet))
        columns=next(rows);digest=hashlib.sha256();raw_digest=hashlib.sha256();count=0
        for row in rows:
            values=[float(v) for v in row];require(len(values)==len(columns),'performance_trace_shape')
            raw=struct.pack('<'+'d'*len(values),*values);digest.update(raw);raw_digest.update(struct.pack('<Q',1));raw_digest.update(raw);count+=1
        capture=load(native/'probe_trial_capture.json')
        require(capture['captured_before_text_export'] is True and capture['samples']==count and capture['trials']==1 and
            capture['encoding']=='trial-u64-time-stimulus-soma-binary64-le-v1' and capture['soma_channels']==len(columns)-2 and
            capture['sha256_samples']==raw_digest.hexdigest(),'performance_pre_text_digest_disagrees')
        return dict(trace=dict(columns=columns,samples=count,binary64_sha256=digest.hexdigest()),capture=capture,packet=packet,
            initial=load(native/'initial-state.json'),final=load(native/'final-state.json'))
try:
    out.mkdir();write('reservation.json',lease)
    if volume is not None:write('storage-mount.json',storage_mount)
    inis=list((sdk_build/'runtime').rglob('NeuroModelerConsole.ini'));require(len(inis)==1,'performance_ini_ambiguous')
    os.environ['LD_LIBRARY_PATH']=q['loader_library_path']
    runtime=snapshot(sdk,executable,inis[0],sdk_build/'build/CMakeCache.txt')
    runtime_path=out/'runtime.json';write('runtime.json',runtime)
    require(runtime['source_closure']['root']['head']==q['sdk_root_commit'],'performance_sdk_root')
    if volume is not None:
        volume_lease=volume.reserve(q['job_id']+'-volume',[dict(path=str(output.parent),access='write'),dict(path=q['recovery_source'],access='read')],ttl_seconds=7200,demands=dict(disk_bytes=512*1024**2))
        write('volume-reservation.json',volume_lease)
    output.mkdir(parents=True);before_actor=_source_snapshot(actor,q['actor_commit']);before_sdk=source_closure(sdk)
    require(before_sdk==runtime['source_closure'],'performance_source_closure')
    thread=threading.Thread(target=guard,daemon=True);thread.start();pairs=[]
    failed=base/'readbacks'/q['recovery_job'];require('artifact_container_changed_during_verification' in load(failed/'failure.json')['reason'],'recovery_failure_binding')
    previous=Path(q['recovery_source']);previous_dirs=list(previous.glob('pair-*-*'));require(len(previous_dirs)==10,'recovery_native_inventory')
    for folder in previous_dirs:require(inspect(folder/'process/contained')['all_processes_closed'],'recovery_native_still_open')
    container=previous/'pair-5-nmrec/native/recording.nmrec';record=next(a for a in load(container.parent/'execution.json')['artifacts'] if a['path']=='recording.nmrec');checks=[]
    for _ in range(2):
        digest=hashlib.sha256()
        with container.open('rb') as data:
            stat=os.fstat(data.fileno());identity=(stat.st_dev,stat.st_ino,stat.st_size,stat.st_mtime_ns)
            for block in iter(lambda:data.read(1048576),b''):digest.update(block)
            after=container.stat();require(identity==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns),'recovery_source_changed')
        require(digest.hexdigest()==record['sha256'] and identity[2]==record['bytes'],'recovery_source_sha_changed');checks.append(dict(identity=identity,sha256=digest.hexdigest(),bytes=identity[2]))
    require(checks[0]==checks[1],'recovery_two_reads_changed')
    analyses={};originals={}
    for protocol in ['legacy','nmrec']:
        folder=previous/('pair-5-'+protocol);analyses[protocol]=audit_execution('probe',folder/'native',load(control/'job.json'),None);originals[protocol]=primary(folder/'native')
    require(originals['legacy']==originals['nmrec'],'recovery_physics_changed')
    write('prior-failure-reanalysis.json',dict(original_job=q['recovery_job'],native_jobs=10,all_native_groups_closed=True,strict_audits_passed=2,pre_text_samples_and_physics_equal=True,container_checks=checks,analysis=analyses,original_failure_retained=True,no_native_calculation_repeated_for_reanalysis=True,original_profile_accepted_as_benchmark=False,original_metadata_tuple_at_failure_unknown=True,scientific_verdict=None))
    for pair in range(5):
        order=('legacy','nmrec') if pair%2==0 else ('nmrec','legacy');runs={};baselines={}
        for protocol in order:
            target=output/('pair-'+str(pair+1)+'-'+protocol);current[0]=target/'process';capture=NativePerformanceCapture(current[0],executable)
            started=time.monotonic()
            run_job('probe',control/'job.json',None,runtime_path,target,600,process_policy=policy,
                recording_policy=default_policy() if protocol=='nmrec' else legacy_policy(),monitor=capture)
            wall=time.monotonic()-started;require(not errors and inspect(current[0]/'contained')['all_processes_closed'],'performance_native_group_open')
            checked=audit_run_manifest(target/'run-manifest.json');require(checked['run_evidence_consistent'],'performance_run_audit')
            observed=primary(target/'native');execution=load(target/'native/execution.json')
            observed['execution']={k:v for k,v in execution.items() if k not in ('artifacts','sha256','probe_wall_seconds')}
            for name in ('initial','final'):observed[name]=hashlib.sha256(json.dumps(observed[name],sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
            runs[protocol]=dict(job_wall_seconds=wall,native_probe_wall_seconds=execution['probe_wall_seconds'],performance=capture.require_complete(),
                primary=observed,manifest=file_record(target/'run-manifest.json'),
                physical_native_files=sum(p.is_file() for p in (target/'native').rglob('*')),
                physical_native_bytes=sum(p.stat().st_size for p in (target/'native').rglob('*') if p.is_file()),
                physical_job_files=sum(p.is_file() for p in target.rglob('*')),
                physical_job_bytes=sum(p.stat().st_size for p in target.rglob('*') if p.is_file()),
                samples_per_full_job_second=observed['trace']['samples']/wall)
            if protocol=='nmrec':runs[protocol]['storage_accounting']=measure_container(target/'native/recording.nmrec')
        require(runs['legacy']['primary']==runs['nmrec']['primary'],'performance_AB_physical_mismatch')
        if pairs:require(runs['legacy']['primary']==pairs[0]['runs']['legacy']['primary'],'performance_pair_not_reproducible')
        row=dict(pair=pair+1,order=list(order),runs=runs);pairs.append(row);write('pair-'+str(pair+1)+'.json',row)
    require(source_closure(sdk)==before_sdk and _source_snapshot(actor,q['actor_commit'])==before_actor,'performance_source_changed')
    require(file_record(Path(__file__))['sha256']==q['driver_sha256'] and file_record(control/'job.json')['sha256']==q['job_file_sha256'],'performance_input_changed')
    medians={k:statistics.median(v['runs'][k]['job_wall_seconds'] for v in pairs) for k in ('legacy','nmrec')}
    write('terminal.json',dict(kind='nmsdk_recording_native_probe_performance',schema_version=1,execution='completed',profile=q['profile'],storage=q['storage'],
        pairs=5,native_jobs=10,alternating_order=True,identical_pre_text_digests_and_physics=True,median_full_job_seconds=medians,
        median_new_over_legacy=medians['nmrec']/medians['legacy'],within_5_percent=medians['nmrec']<=1.05*medians['legacy'],
        full_matrix_complete=False,monitor_errors=errors,full_R1_R4_acceptance=False,scientific_verdict=None))
except BaseException as error:
    if out.exists():write('failure.json',dict(reason=str(error),traceback=traceback.format_exc(),scientific_verdict=None))
    raise
finally:
    end.set()
    if 'thread' in globals():thread.join(timeout=15)
    p=current[0]
    if p is None or not (p/'contained/request.json').exists() or inspect(p/'contained')['all_processes_closed']:
        if volume_lease is not None:volume.release(volume_lease['token'],note='Owned performance profile and native groups closed')
        registry.release(lease['token'],note='Owned performance profile and native groups closed')
