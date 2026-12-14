"""Bounded server-side controls for a finite campaign; no scientific DATA parsing.

Called through SSH by the .14 manager. Existing frozen workers perform all
model operations and scientific audits. These functions inspect real handles,
check existing reservations and retain exact source-bound lookup bytes.
"""
import base64
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import uuid

GIB=1024**3
LAYOUTS={
    'Elder':('/home/user/dendr-timelearner2','/home/user/timelearner-refactor','elder-console-20261207-a1',16),
    'Jump12':('/home/user/dendr-timelearner2','/home/user/timelearner-refactor','historical-python-support-20261207-a1',32),
    'M40':('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work','/media/user/Data/TimeLearnerRefactor','historical-python-support-20261207-a1',64),
    'Worker4':('/home/user/dendr-timelearner2','/home/user/Nmsdk-experiments','historical-python-support-20261207-a1',16)}


def unit_state(unit):
    p=subprocess.run(['systemctl','--user','show',unit,'-p','LoadState','-p','ActiveState','-p','MainPID'],capture_output=True,text=True)
    return dict(line.split('=',1) for line in p.stdout.splitlines() if '=' in line)


def live(state):
    return int(state.get('MainPID','0'))>0 or state.get('ActiveState') in ('active','activating','deactivating')


def phase_resources(q,host):
    """The same fixed phase ceilings enforced by the pinned actual worker."""
    if q['kind'] in ('dendr_timelearner2_condition_Train','dendr_timelearner2_condition_frequency_control'):
        assert q['schema_version']==4 and q['worker_host']==host and host!='Worker4'
        p=q['execution_profile']
        return dict(memory=p['worker_memory_bytes'],disk=p['worker_disk_bytes'],primary=p['primary_disk_bytes'],
            parent=8*GIB,seconds=112000,worker='dendr_training_condition.py')
    if q['kind']=='dendr_timelearner2_locked_condition_Test':
        assert q['schema_version']==2 and q['worker_host']==host
        p=q['execution_profile']
        return dict(memory=p['worker_memory_bytes'],disk=p['worker_disk_bytes'],primary=p['primary_disk_bytes'],
            parent=p['worker_memory_bytes']-p['native_memory_bytes'],seconds=25200,worker='dendr_test_condition.py')
    assert q['kind']=='dendr_timelearner2_condition_Cal' and not q.get('preflight_only',False)
    frequency=q['source_frequency_hz'];assert frequency in (2000,20000)
    source=(1 if frequency==2000 else 4)*GIB;local=q.get('executor_local_restoration',False)
    if q.get('compact_calibration',False):
        p=q['compact_calibration_admission']
        assert host=='Worker4' and frequency==2000 and q['condition_id'] in (
            'dtl2_classic_span25_c1000pf_ns_canonical_b512_b',
            'dtl2_classic_span25_c1000pf_rs_canonical_b128_b','dtl2_classic_span25_c1000pf_rs_canonical_b512_b')
        assert p['condition_id']==q['condition_id'] and p['native_memory_bytes']==p['controller_memory_bytes']==2*GIB and p['worker_memory_bytes']==4*GIB
        return dict(memory=4*GIB,disk=source*(4 if local else 2)+128*1024**2,
            primary=source*3+128*1024**2,parent=2*GIB,seconds=25200,worker='dendr_calibration_condition.py')
    return dict(memory=(10 if host=='Worker4' else 12)*GIB,
        disk=source*(4 if local else 2)+128*1024**2,
        primary=(GIB if host=='M40' else source+16*1024**2) if local else source*3+128*1024**2,
        parent=4*GIB,seconds=25200,worker='dendr_calibration_condition.py')


def execute(payload):
    assert sys.platform=='linux';host=payload['worker_host'];assert host in LAYOUTS
    base_text,host_text,sdk_id,floor=LAYOUTS[host];base=Path(base_text);host_root=Path(host_text);sdk=base/'sdk'/sdk_id
    sys.dont_write_bytecode=True;sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
    from Scripts.StructTrain.TimeLearner.native_evidence import load,require
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    primary=Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
    ctx=ArchiveContext(primary,'dendr-timelearner2',payload['archive_id'],payload['storage_id'],'primary');ctx.checked()
    def snapshot():
        main=Reservations.read_snapshot(host_root/'resource-reservations.sqlite3')
        volume=Reservations.read_snapshot(host_root/'resource-reservations-disk2tb.sqlite3')
        mem=int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))*1024
        return dict(main_available=main['available'],primary_available=volume['available'],
            actual_available_memory=mem,actual_local_free=shutil.disk_usage(base).free,
            actual_primary_free=shutil.disk_usage(primary).free,
            held=[dict(job_id=r['job_id'],owner_status=r['owner_status'],demands=r['demands'])
                for r in main['leases'] if r['state']=='held'])
    if payload['action']=='resources':
        result=snapshot()
        return result
    if payload['action']=='prepare_parallel_capacity':
        return parallel_capacity_transition(host,base,host_root)
    job=payload['job_id'];assert 0<len(job)<=180 and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-_' for c in job)
    incoming=primary/'incoming'/job;raw=(incoming/'request.json').read_bytes()
    require(hashlib.sha256(raw).hexdigest()==payload['request_sha256'],'campaign_request_changed')
    q=json.loads(raw);require(q['job_id']==job and q['unit']=='dendr-timelearner2-'+job,'campaign_job_identity')
    if 'worker_host' in q:require(q['worker_host']==host,'campaign_wrong_worker_host')
    control=base/'controls'/job;preflight=payload.get('preflight',False);suffix='-preflight' if preflight else ''
    output=base/'readbacks'/(job+suffix);unit=q['unit']+suffix+'.service';state=unit_state(unit)
    if live(state):return dict(state='live',unit=unit,handle=state)
    terminal=output/'terminal.json'
    if terminal.exists():
        end=load(terminal)
        require(end['execution']=='completed' and end['validity']=='valid','campaign_invalid_terminal')
        closure=output/'native-closures.json'
        if closure.exists():
            rows=load(closure);require(rows['all_processes_closed'],'campaign_unclosed_native_declaration')
            for row in rows['cases']:
                case=Path(row['output']).resolve(strict=True);require(case.is_relative_to(output),'campaign_foreign_native_output')
                require(inspect(case/'process/contained')['all_processes_closed'],'campaign_original_native_still_live')
        if not preflight:
            p=end['publication'];v=p['packing']['verification']
            require(v['all_original_bytes_verified'] and p['restoration']['source_archive_modified'] is False and
                p['restoration']['archive_members_verified']==v['files'],'campaign_incomplete_publication')
        if payload['action']=='retire':
            return retire_closed(payload,q,output,end,ctx,host_root,sdk)
        if payload['action']!='publish_lookups':
            return dict(state='completed',unit=unit,handle=state,terminal_base64=base64.b64encode(terminal.read_bytes()).decode())
    elif output.exists():
        native=[]
        for case in sorted((output/'source/cases').glob('*')):
            contained=case/'process/contained'
            if (contained/'request.json').exists():
                observed=inspect(contained)
                if not observed['all_processes_closed']:
                    native.append(dict(output=str(case),observation=observed))
        if native:return dict(state='native_live_without_controller',unit=unit,handle=state,native_groups=native)
        return dict(state='stopped_without_valid_terminal',unit=unit,handle=state,
            failure=load(output/'failure.json') if (output/'failure.json').exists() else None)
    elif payload['action']=='observe':return dict(state='not_started',unit=unit,handle=state)
    if payload['action']=='publish_lookups':
        require(terminal.exists() and not preflight,'campaign_lookup_requires_closed_job')
        work=output/'source';science=load(work/'result.json')
        paths={'terminal.json':terminal,'scientific-result.json':work/'result.json'}
        for label,key in [('physical-model.json','source_snapshot'),('physical-model.json','selected_frozen_model')]:
            if key in science:paths[label]=Path(science[key]['path'])
        for label,relative in [('training-job.json','cases/train/native/job.json'),('numerical-job.json','cases/numerical/native/job.json'),
            ('characterisation-result.json','cases/characterisation/independent-evaluation.json'),
            ('candidate-result.json','cases/candidate/independent-evaluation.json'),
            ('confirmation-result.json','cases/confirmation/independent-evaluation.json'),('threshold-proposal.json','threshold-proposal.json'),
            ('Test-result.json','cases/Test/independent-evaluation.json'),('Historical-result.json','cases/Historical/independent-evaluation.json'),
            ('ColdTarget-result.json','cases/ColdTarget/independent-evaluation.json'),('cold-replay-comparison.json','cold-replay-comparison.json')]:
            if (work/relative).exists():paths[label]=work/relative
        published=primary/'runs'/job;existing={label:load(published/(label+'.archive.json'))
            for label in paths if (published/(label+'.archive.json')).exists()}
        if len(existing)==len(paths):return dict(state='lookups_retained',references=existing)
        require(sum(p.stat().st_size for p in paths.values())<=63*1024**2,'campaign_lookup_byte_limit')
        available=snapshot()
        if (available['main_available']['slots']<1 or available['main_available']['memory_bytes']<GIB or
            available['main_available']['disk_bytes']<64*1024**2 or available['primary_available']['disk_bytes']<64*1024**2):
            return dict(state='deferred_resources',operation='retain_closed_source_lookups')
        main=Reservations.open_existing(host_root/'resource-reservations.sqlite3')
        volume=Reservations.open_existing(host_root/'resource-reservations-disk2tb.sqlite3');lease=disk=None
        try:
            attempt='dtl2-lookup-'+job+'-'+uuid.uuid4().hex[:12]
            lease=main.reserve(attempt,[dict(path=str(output),access='read'),dict(path=str(sdk),access='read')],
                ttl_seconds=600,demands=dict(slots=1,memory_bytes=GIB,disk_bytes=64*1024**2))
            disk=volume.reserve(attempt,[dict(path=str(p),access='write') for p in (primary/'objects',published)],
                ttl_seconds=600,demands=dict(disk_bytes=64*1024**2))
            index=load(resolve(end['publication']['references']['bundle/bundle.json'],ctx));refs={}
            for label,path in paths.items():
                require(path.resolve(strict=True).is_relative_to(output),'campaign_lookup_foreign_file')
                record=file_record(path)
                if label!='terminal.json':
                    member='controller/'+path.relative_to(work).as_posix()
                    require(index['members'][member]==dict(bytes=record['size'],sha256=record['sha256']),
                        'campaign_lookup_source_index_join')
                ref=store(path,ctx);sidecar=published/(label+'.archive.json')
                if sidecar.exists():require(load(sidecar)==ref,'campaign_existing_lookup_changed')
                else:write_json_record(sidecar,ref,output_root=published)
                refs[label]=ref
            return dict(state='lookups_retained',references=refs,native_operations_repeated=0)
        finally:
            if disk:volume.release(disk['token'],note='Exact retained source lookup bytes published without model operations')
            if lease:main.release(lease['token'],note='Closed source metadata transfer completed')
    require(payload['action']=='start' and not output.exists(),'campaign_not_an_unstarted_phase')
    resource_q=q
    if q['kind']=='dendr_timelearner2_condition_Cal':
        corpus_raw=(incoming/'corpus.json').read_bytes()
        require(hashlib.sha256(corpus_raw).hexdigest()==q['files']['corpus.json'],'campaign_corpus_changed')
        resource_q=dict(q,source_frequency_hz=json.loads(corpus_raw)['frequency_hz'])
    need=phase_resources(resource_q,host);s=snapshot()
    if not (s['main_available']['slots']>=1 and s['main_available']['memory_bytes']>=need['memory'] and
        s['main_available']['disk_bytes']>=need['disk'] and s['primary_available']['disk_bytes']>=need['primary'] and
        s['actual_available_memory']>=need['memory']+GIB and s['actual_local_free']>=need['disk']+floor*GIB and
        s['actual_primary_free']>=need['primary']+64*GIB):
        return dict(state='deferred_resources',required=need,observed=s)
    if not control.exists():
        shutil.copytree(incoming,control);(control/'.gitattributes').write_bytes(b'* -text\n')
        for args in (['init'],['-c','core.autocrlf=false','add','.'],
            ['-c','user.name=Codex','-c','user.email=codex@local','commit','-m','Freeze one finite campaign request']):
            subprocess.run(['git','-C',str(control),*args],check=True,capture_output=True)
    require((control/'request.json').read_bytes()==raw,'campaign_existing_control_changed')
    for name,sha in q['files'].items():require(hashlib.sha256((control/name).read_bytes()).hexdigest()==sha,'campaign_control_file_changed')
    require(hashlib.sha256((control/need['worker']).read_bytes()).hexdigest()==q['worker_sha256'],'campaign_worker_changed')
    if not preflight:
        p=load(base/'readbacks'/(job+'-preflight/terminal.json'))
        require(p['execution']=='completed' and p['validity']=='valid' and
            p.get('native_calls',p.get('native_model_calls'))==0,'campaign_successful_zero_call_preflight_required')
    args=['systemd-run','--user','--unit='+q['unit']+suffix,
        '--property=MemoryMax='+str(2*GIB if preflight else need['parent']),
        '--property=MemorySwapMax=0','--property=TasksMax=256',
        '--property=RuntimeMaxSec='+str(600 if preflight else need['seconds']),
        '--property=KillMode=control-group','/usr/bin/python3','-B',str(control/need['worker']),str(control)]
    if preflight:args.append('--preflight')
    p=subprocess.run(args,capture_output=True,text=True);require(p.returncode==0,'campaign_systemd_submission_failed:'+p.stderr)
    return dict(state='submitted',unit=unit,submission_stderr=p.stderr,
        admission_snapshot=s,declared_phase_resources=need)
