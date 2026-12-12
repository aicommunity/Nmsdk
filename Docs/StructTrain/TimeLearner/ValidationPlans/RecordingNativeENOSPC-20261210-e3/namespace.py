import os,sys,json,errno,subprocess,shutil,hashlib,struct,select
from pathlib import Path
control=Path(sys.argv[1]);out=Path(sys.argv[2]);binary=Path(sys.argv[3])
q=json.loads((control/'request.json').read_bytes());sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.trace_io import iter_trace_records,TraceError
assert os.readlink('/proc/self/ns/mnt')!=sys.argv[4]
volume=out/'tmpfs'
subprocess.run(['/usr/bin/mount','-t','tmpfs','-o','size=16M,nodev,nosuid,noexec,mode=0700','nmrec-native-enospc',str(volume)],check=True)
free=lambda:os.statvfs(volume).f_bavail*os.statvfs(volume).f_frsize
capacity=free();assert 0<capacity<=16*1024**2
partial=volume/'partial.nmrec';probe=(volume/'probe').open('xb',buffering=0)
with (out/'native-stderr.log').open('xb') as stderr:
    process=subprocess.Popen([str(binary),str(partial)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=stderr)
    try:
        assert select.select([process.stdout],[],[],30)[0],'native READY timeout'
        assert process.stdout.readline()==b'READY\n'
        with (volume/'filler').open('xb',buffering=0) as filler:
            while free()>128*1024:assert filler.write(b'x'*65536)==65536
        before=free();stdout,_=process.communicate(b'GO\n',timeout=60)
        assert process.returncode==0 and stdout==b'EXPECTED_RECORDING_FAILURE\n',(process.returncode,stdout)
    finally:
        if process.poll() is None:process.kill();process.wait()
actual_errno=None
try:probe.write(b'kernel ENOSPC probe')
except OSError as error:actual_errno=error.errno
assert actual_errno==errno.ENOSPC and free()==0
probe.close();saved=out/'partial.nmrec';shutil.copyfile(partial,saved)
with saved.open('rb') as data:decoded=list(iter_trace_records(data,diagnostic=True))
closures=[r for r in decoded if r['kind']=='record' and r['type']==7]
assert len(closures)==1 and closures[0]['value']['sample_count']==2
assert closures[0]['value']['complete'] and closures[0]['value']['valid']
status=decoded[-1];assert not status['physical_complete'] and not status['lifecycle_closed'] and status['observations']==1 and status['samples']==2
tiles=[r for r in decoded if r['kind']=='sample_tile']
assert struct.pack('<d',tiles[0]['time'])==struct.pack('<d',-0.)
try:
    with saved.open('rb') as data:list(iter_trace_records(data))
except TraceError as error:strict_error=str(error)
else:raise AssertionError('strict reader accepted interrupted native recording')
result=dict(kind='recording_native_actual_enospc',execution='completed',actual_os_errno=actual_errno,
    tmpfs_capacity_bytes=capacity,free_before_writer_failure=before,free_after_writer_failure=free(),
    namespace=os.readlink('/proc/self/ns/mnt'),diagnostic_status=status,strict_reader_error=strict_error,
    partial_bytes=saved.stat().st_size,partial_sha256=hashlib.sha256(saved.read_bytes()).hexdigest(),
    no_neural_models_calculated=True,scientific_verdict=None,full_R1_R4_acceptance=False)
with (out/'result.json').open('x') as stream:json.dump(result,stream,indent=2)
