import os,sys,json,errno,random,subprocess,shutil,hashlib,struct
from pathlib import Path
control=Path(__file__).resolve().parent;q=json.loads((control/'request.json').read_bytes())
sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.trace_io import TraceSessionWriter,FrameReader,iter_trace_records,TraceError
out=Path(q['output']);volume=out/'tmpfs'
assert os.readlink('/proc/self/ns/mnt')!=q['parent_mount_namespace']
assert os.readlink('/proc/self/ns/user')!=q['parent_user_namespace']
assert os.geteuid()==0 and Path('/proc/self/cgroup').read_text()==q['parent_cgroup']
subprocess.run(['/usr/bin/mount','-t','tmpfs','-o','size=16M,nodev,nosuid,noexec,mode=0700','nmrec-owned-enospc',str(volume)],check=True)
mounted=[line.split(' - ',1) for line in Path('/proc/self/mountinfo').read_text().splitlines() if line.split()[4]==str(volume)]
assert len(mounted)==1 and mounted[0][1].split()[0]=='tmpfs'
free=lambda:os.statvfs(volume).f_bavail*os.statvfs(volume).f_frsize
capacity=free();assert 0<capacity<=16*1024**2
record=volume/'partial.nmrec';sink=record.open('xb',buffering=0);probe=(volume/'enospc-probe').open('xb',buffering=0)
writer=TraceSessionWriter(sink,dict(synthetic_codec_fixture=True,actual_ENOSPC=True))
stream=writer.register_stream([dict(name=str(i),source='synthetic_fault_fixture',units='raw') for i in range(17)])
writer.begin_trial(stream,dict(trial_id='closed-before-failure'))
writer.append_sample(stream,-0.,[-0.]*17);writer.append_sample(stream,.1,[1.]*17)
writer.end_observation(stream,complete=True,valid=True,reason='synthetic_fixture_closed')
writer.begin_trial(stream,dict(trial_id='interrupted-by-disk-full'))
with (volume/'filler').open('xb',buffering=0) as filler:
    while free()>128*1024:assert filler.write(b'x'*65536)==65536
before=free();failure=None;actual_errno=None;generated=0;rng=random.Random(39173)
try:
    for generated in range(20000):writer.append_sample(stream,.2+generated*.0005,[rng.random() for _ in range(17)])
except (OSError,TraceError) as error:failure=dict(type=type(error).__name__,reason=str(error),errno=getattr(error,'errno',None))
assert failure is not None and writer.writer.failed and not writer.closed and not writer.writer.closed
try:probe.write(b'actual kernel disk full')
except OSError as error:actual_errno=error.errno
assert actual_errno==errno.ENOSPC and free()==0
try:writer.end_observation(stream,complete=True,valid=True,reason='must-not-publish')
except (OSError,TraceError):pass
else:raise AssertionError('failed writer accepted a fabricated close')
sink.close();probe.close()
saved=out/'partial.nmrec';shutil.copyfile(record,saved)
with saved.open('rb') as data:
    diagnostic=FrameReader(data,diagnostic=True);frames=list(diagnostic)
assert not diagnostic.complete and diagnostic.error and not any(f.kind==65535 for f in frames)
with saved.open('rb') as data:decoded=list(iter_trace_records(data,diagnostic=True))
closures=[r for r in decoded if r['kind']=='record' and r['type']==7]
assert len(closures)==1 and closures[0]['value']['sample_count']==2 and closures[0]['value']['complete'] is True
status=decoded[-1];assert not status['physical_complete'] and not status['lifecycle_closed'] and status['observations']==1 and status['samples']==2
try:
    with saved.open('rb') as data:list(iter_trace_records(data))
except TraceError as error:strict_error=str(error)
else:raise AssertionError('strict reader accepted interrupted recording')
tiles=[r for r in decoded if r['kind']=='sample_tile'];assert tiles[0]['time']==0 and struct.pack('<d',tiles[0]['time'])==struct.pack('<d',-0.)
result=dict(kind='nmsdk_recording_actual_ENOSPC',schema_version=1,execution='completed',
    writer='Python TraceSessionWriter only; native C++ ENOSPC remains a separate gate',
    isolated_mount_namespace=os.readlink('/proc/self/ns/mnt'),isolated_user_namespace=os.readlink('/proc/self/ns/user'),
    parent_mount_namespace=q['parent_mount_namespace'],parent_cgroup=q['parent_cgroup'],mount=mounted[0],
    tmpfs_capacity_bytes=capacity,free_before_writer_failure=before,free_after_writer_failure=free(),
    actual_os_errno=actual_errno,writer_error=failure,generated_rows_before_failure=generated,
    diagnostic_status=status,strict_reader_error=strict_error,closed_observations_recovered=1,
    partial_bytes=saved.stat().st_size,partial_sha256=hashlib.sha256(saved.read_bytes()).hexdigest(),
    no_neural_models_calculated=True,scientific_verdict=None,full_R1_R4_acceptance=False)
with (out/'result.json').open('x') as f:json.dump(result,f,indent=2);f.write('\n')
# The private mount is destroyed with this process namespace. Nothing is mounted
# into the host namespace, and the host's mountpoint remains its own empty dir.
