import os,sys,json,errno,subprocess,shutil,hashlib,struct,select
from pathlib import Path
control=Path(__file__).parent;q=json.loads((control/'request.json').read_bytes())
sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.trace_io import FrameReader,iter_trace_records,TraceError
out=Path(q['output']);volume=out/'tmpfs'
assert os.readlink('/proc/self/ns/mnt')!=q['parent_mount_namespace']
assert os.readlink('/proc/self/ns/user')!=q['parent_user_namespace']
assert os.geteuid()==0 and Path('/proc/self/cgroup').read_text()==q['parent_cgroup']
subprocess.run(['/usr/bin/mount','-t','tmpfs','-o','size=16M,nodev,nosuid,noexec,mode=0700','nmrec-owned-native-enospc',str(volume)],check=True)
mounted=[line.split(' - ',1) for line in Path('/proc/self/mountinfo').read_text().splitlines() if line.split()[4]==str(volume)]
assert len(mounted)==1 and mounted[0][1].split()[0]=='tmpfs'
free=lambda:os.statvfs(volume).f_bavail*os.statvfs(volume).f_frsize
capacity=free();assert 0<capacity<=16*1024**2
record=volume/'partial.nmrec';probe=(volume/'enospc-probe').open('xb',buffering=0)
child=subprocess.Popen([q['native_binary'],str(record)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
try:
    assert select.select([child.stdout],[],[],20)[0],'native_writer_READY_timeout'
    assert child.stdout.readline()==b'READY\n'
    with (volume/'filler').open('xb',buffering=0) as filler:
        try:
            while True:assert filler.write(b'x'*65536)>0
        except OSError as error:assert error.errno==errno.ENOSPC
    assert free()==0
    try:probe.write(b'actual kernel disk full')
    except OSError as error:actual_errno=error.errno
    else:raise AssertionError('native_ENOSPC_volume_not_full')
    assert actual_errno==errno.ENOSPC
    stdout,stderr=child.communicate(b'GO\n',timeout=30)
    (out/'native.stdout').write_bytes(b'READY\n'+stdout);(out/'native.stderr').write_bytes(stderr)
    assert child.returncode==0 and b'EXPECTED_RECORDING_FAILURE' in stdout,'native_writer_did_not_detect_failure'
finally:
    if child.poll() is None:child.kill();child.wait()
    probe.close()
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
else:raise AssertionError('strict_reader_accepted_interrupted_native_recording')
tiles=[r for r in decoded if r['kind']=='sample_tile']
assert struct.pack('<d',tiles[0]['time'])==struct.pack('<d',-0.)
result=dict(kind='nmsdk_recording_actual_ENOSPC',schema_version=1,execution='completed',writer='native C++ RecordingSession',
    isolated_mount_namespace=os.readlink('/proc/self/ns/mnt'),isolated_user_namespace=os.readlink('/proc/self/ns/user'),
    parent_mount_namespace=q['parent_mount_namespace'],parent_cgroup=q['parent_cgroup'],mount=mounted[0],
    tmpfs_capacity_bytes=capacity,actual_os_errno=actual_errno,diagnostic_status=status,strict_reader_error=strict_error,
    closed_observations_recovered=1,partial_bytes=saved.stat().st_size,partial_sha256=hashlib.sha256(saved.read_bytes()).hexdigest(),
    native_process_closed=True,no_neural_models_calculated=True,scientific_verdict=None,full_R1_R4_acceptance=False)
(out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
