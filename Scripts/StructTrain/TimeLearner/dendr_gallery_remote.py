"""Worker4 controls for frozen Cal gallery derivatives; never call Native."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys


def execute(payload):
    assert sys.platform=='linux';sys.dont_write_bytecode=True
    base=Path('/home/user/dendr-timelearner2');host=Path('/home/user/Nmsdk-experiments')
    sys.path.insert(0,str(base/'sdk/historical-python-support-20261207-a1'))
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.native_evidence import require,load
    root=Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
    ArchiveContext(root,'dendr-timelearner2',payload['archive_id'],payload['storage_id'],'primary').checked()
    mode=payload['mode'];require(mode in ('plot','publish','dry','execute'),'gallery_queue_mode')
    job=payload['job_id'];require(0<len(job)<=180 and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-_' for c in job),'gallery_queue_identity')
    suffix='-'+mode if mode in ('dry','execute') else ''
    output=base/'readbacks'/(job+suffix);control=base/'controls'/job;incoming=root/'incoming'/job
    unit='dendr-timelearner2-'+job+suffix
    p=subprocess.run(['systemctl','--user','show',unit+'.service','-p','LoadState','-p','ActiveState','-p','MainPID','-p','Result'],capture_output=True,text=True)
    handle=dict(l.split('=',1) for l in p.stdout.splitlines() if '=' in l)
    if int(handle.get('MainPID','0'))>0 or handle.get('ActiveState') in ('active','activating','deactivating'):
        return dict(state='live',handle=handle)
    terminal=output/('result.json' if mode=='publish' else 'terminal.json')
    if terminal.exists():
        end=load(terminal)
        require(end['execution']=='completed' and end['validity']=='valid' and end['native_model_calls']==0,'gallery_queue_invalid_terminal')
        require(handle.get('MainPID','0')=='0' and handle.get('ActiveState')=='inactive','gallery_queue_terminal_handle_disagreement')
        return dict(state='complete',handle=handle)
    if output.exists() or handle.get('ActiveState')=='failed':
        return dict(state='failed',handle=handle,failure=load(output/'failure.json') if (output/'failure.json').exists() else None)
    if payload['action']=='observe':return dict(state='absent',handle=handle)
    require(payload['action']=='start' and handle.get('LoadState')=='not-found','gallery_queue_new_attempt_required')
    G=1024**3;mem=(8 if mode=='plot' else 4 if mode=='publish' else 1)*G
    disk=(16 if mode=='plot' else 12 if mode=='publish' else 0)*G if mode in ('plot','publish') else 64*1024**2
    primary=G if mode in ('plot','publish') else 64*1024**2
    m=Reservations.read_snapshot(host/'resource-reservations.sqlite3')['available']
    d=Reservations.read_snapshot(host/'resource-reservations-disk2tb.sqlite3')['available']
    actual=int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))*1024
    if not (m['slots']>=1 and m['memory_bytes']>=mem and m['disk_bytes']>=disk and d['disk_bytes']>=primary and
            actual>=mem+G and shutil.disk_usage(base).free>=16*G+disk and shutil.disk_usage(root).free>=64*G+primary):
        return dict(state='deferred_resources',handle=handle)
    if mode=='publish':
        worker=incoming/'publisher.py'
        require(hashlib.sha256(worker.read_bytes()).hexdigest()==payload['publisher_sha256'],'gallery_queue_publisher_changed')
        args=['/usr/bin/python3','-B',str(worker),payload['producer_job'],job,'Worker4']
    else:
        raw=(incoming/'request.json').read_bytes();require(hashlib.sha256(raw).hexdigest()==payload['request_sha256'],'gallery_queue_packet_changed')
        q=json.loads(raw);require(q['job_id']==job and q['worker_host']=='Worker4' and q['schema_version']==2,'gallery_queue_wrong_request')
        if mode=='plot':require(q['source_phase'] in ('characterisation','candidate','confirmation'),'gallery_queue_only_Cal')
        if mode=='execute':require(control.is_dir(),'gallery_queue_dry_controls_missing')
        else:
            require(not control.exists(),'gallery_queue_orphaned_controls_manual_review')
            shutil.copytree(incoming,control);(control/'.gitattributes').write_text('* -text\n')
            for cmd in (['git','init','-q'],['git','add','.'],['git','-c','user.name=DendrTimeLearner2','-c','user.email=dendr-timelearner2@local','commit','-qm','Freeze finite gallery queue packet']):
                subprocess.run(cmd,cwd=control,check=True,capture_output=True)
        require((control/'request.json').read_bytes()==raw,'gallery_queue_controls_changed')
        for n,sha in q['files'].items():require(hashlib.sha256((control/n).read_bytes()).hexdigest()==sha,'gallery_queue_worker_changed')
        python=base/'python-environments/gallery-20261210-a1/bin/python' if mode=='plot' else Path('/usr/bin/python3')
        args=[str(python),'-B',str(control/'worker.py'),str(control)]+([] if mode=='plot' else [mode])
    cmd=['systemd-run','--user','--unit='+unit,'--property=MemoryMax='+str(mem),'--property=MemorySwapMax=0',
        '--property=TasksMax=256','--property=RuntimeMaxSec=3600','--property=KillMode=control-group']
    if mode=='plot':cmd+=['--setenv=MPLBACKEND=Agg','--setenv=MPLCONFIGDIR='+str(output/'matplotlib-cache')]
    r=subprocess.run(cmd+args,capture_output=True,text=True,check=True)
    return dict(state='submitted',unit=unit,launch=r.stderr)
