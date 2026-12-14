"""Addressed launcher for one schema3 B512 case; no generic Worker4 admission."""
import sys,json,hashlib,subprocess
from pathlib import Path
sys.dont_write_bytecode=True
HOME=Path('C:/Users/User/.codex/worktrees/dendr-timelearner2')
REPO=HOME/'nmsdk';WORK=HOME/'management/short25-b512-compact-20261211-a1'
CONDITION='dtl2_classic_span25_c1000pf_ns_canonical_b512_b';GIB=1024**3


def addressed_resources(q,host,expected):
    assert host==q['worker_host']=='Worker4' and q['schema_version']==3
    assert q['kind']=='dendr_timelearner2_condition_Train' and q['condition_id']==CONDITION
    assert q['resource_pilot'] is q['technical_repeat'] is q['technical_retry'] is False
    p=q['short_bridge_admission'];assert p==expected and p['condition_id']==CONDITION
    assert p['native_memory_bytes']==3*GIB and p['controller_memory_during_native_bytes']==2*GIB
    assert p['worker_memory_bytes']==5*GIB and p['source_ceiling_bytes']==2*GIB
    assert p['worker_disk_bytes']==8*GIB+128*1024**2 and p['primary_disk_bytes']==3*GIB
    return dict(memory=p['worker_memory_bytes'],disk=p['worker_disk_bytes'],primary=p['primary_disk_bytes'],
        parent=2*GIB,seconds=112000,worker='dendr_training_condition.py')


def main():
    sys.path.insert(0,str(REPO))
    from Scripts.StructTrain.TimeLearner.native_evidence import load,require
    from Scripts.StructTrain.TimeLearner.dendr_study import contexts
    from Scripts.StructTrain.TimeLearner.external_archive import resolve
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    action=sys.argv[1];require(action in ('resources','preflight','run','observe','observe-preflight'),'B512_actor_action')
    prep=load(WORK/'preparation.json');ctx=contexts(load(HOME/'management/matrix-manager-20261211-a7/storage.json'))
    root=ctx['primary'].checked();job=prep['job_id'];incoming=root/'incoming'/job
    raw=(incoming/'request.json').read_bytes();q=json.loads(raw)
    require(hashlib.sha256(raw).hexdigest()==prep['request_sha256'],'B512_actor_request_changed')
    ref=load(root/'runs/b512-compact-preparation-20261211-a1/request.json.archive.json')
    require(resolve(ref,ctx['primary']).read_bytes()==raw==resolve(ref,ctx['replica']).read_bytes(),
        'B512_actor_packet_not_retained')
    expected=prep['B512_resource_admission'];addressed_resources(q,'Worker4',expected)
    intent=root/'runs/study-control/scientific-intents'/(CONDITION+'-f2000.json')
    if action in ('preflight','run') and intent.exists():
        require(load(intent)['job_id']==job,'B512_actor_another_scientific_attempt_already_exists')
        # A retained intent is permanent, including after executor retirement.
        # A repeated launch request can only observe that existing attempt.
        action='observe'
    if action in ('preflight','run'):
        def git(*args):
            p=subprocess.run(['git','-c','core.longpaths=true','-c','core.autocrlf=false',*args],cwd=REPO,
                capture_output=True,timeout=45,creationflags=0x08000000)
            require(p.returncode==0,'B512_actor_git_verification_failed');return p.stdout
        head=git('rev-parse','HEAD').decode().strip()
        require(not git('status','--porcelain').strip(),'B512_actor_code_not_clean')
        remote=git('ls-remote','--exit-code','origin','refs/heads/dendr_timelearner2').decode().split()[0]
        require(head==remote,'B512_actor_code_not_published_on_study_branch')
        for name,digest in {**q['files'],'dendr_training_condition.py':q['worker_sha256']}.items():
            require(hashlib.sha256((incoming/name).read_bytes()).hexdigest()==digest,'B512_actor_input_changed')
            if name.endswith('.py'):
                require(hashlib.sha256(git('show',head+':Scripts/StructTrain/TimeLearner/'+name)).hexdigest()==digest,
                    'B512_actor_worker_source_not_published')
        dispatch=root/'runs/study-control/dispatch-intents'/(CONDITION+'-f2000.json')
        require(not dispatch.exists() or load(dispatch)['job_id']==job,'B512_actor_another_dispatch_already_bound')
        software=dict(published_root_commit=head,condition_id=CONDITION,request_sha256=prep['request_sha256'],
            additional_bootstrap_memory_margin_bytes=256*1024**2,resource_profile_caps_unchanged=True)
        path=WORK/(action+'-software.json')
        if path.exists():require(load(path)==software,'B512_actor_launch_software_changed')
        else:write_json_record(path,software,output_root=WORK)
    program=(WORK/'addressed-remote.py').read_text(encoding='utf8')
    require(hashlib.sha256(program.encode()).hexdigest()==load(WORK/'actor-qualification.json')['remote_source_sha256'],
        'B512_actor_remote_source_changed')
    phase_action='start' if action in ('preflight','run') else ('resources' if action=='resources' else 'observe')
    payload=dict(worker_host='Worker4',action=phase_action,job_id=job,request_sha256=prep['request_sha256'],
        archive_id=ctx['primary'].archive_id,storage_id=ctx['primary'].storage_id,
        preflight=action in ('preflight','observe-preflight'))
    code=program+'\nprint(json.dumps(addressed_execute('+repr(payload)+')))\n'
    p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=10','-J','user@10.245.1.12',
        'user@10.245.1.4','python3','-B','-'],input=code.encode(),capture_output=True,timeout=90,creationflags=0x08000000)
    # An observation failure never triggers another launch in this actor.
    require(p.returncode==0,'B512_actor_remote_observation_failed:'+p.stderr.decode(errors='replace')[-2000:])
    result=json.loads(p.stdout)
    with (WORK/'actor-events.jsonl').open('a',encoding='utf8') as stream:
        stream.write(json.dumps(dict(action=action,result=result),allow_nan=False)+'\n')
    print(json.dumps(result),flush=True)


if __name__=='__main__':main()
