"""One declared cold Classic/Rs retry with physical export before history.

Reuses the original configuration and operational budget declaration. It checks
the actual cold graph and four assigned-input probes before Train. Full history
audit and recognition are separate later operations, never implicit success.
"""
from pathlib import Path
import argparse
import gc
import json
import os
import shutil
import sys
import time
import traceback


def load(path):
    return json.loads(Path(path).read_bytes())


def require(value, reason):
    if not value:
        raise ValueError(reason)


def run(request):
    request=Path(request).resolve(strict=True);C=request.parent;q=load(request)
    B=Path(q['base']);A=Path(q['actor']);O=B/'readbacks'/q['job_id']
    require(sys.platform=='linux' and B==Path('/home/user/Nmsdk-experiments') and
        C==B/'requests'/q['job_id'] and not O.exists() and A.is_relative_to(B) and
        q['kind']=='timelearner_linux_cold_Rs_budget_search' and q['schema_version']==1,
        'cold_Rs_owned_scope')
    sys.path.insert(0,str(A))
    from Scripts.StructTrain.TimeLearner.contained_runner import execute
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    from Scripts.StructTrain.TimeLearner.native_characterization import prepare_job
    from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution,validate_job
    from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
    from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes,_source_snapshot
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.runtime import applied_loader_environment,file_record,snapshot,source_closure
    from Scripts.StructTrain.TimeLearner.rs_search_budget import declare_job
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    require(file_record(C/'worker.py')['sha256']==q['worker_sha256'] and
        file_record(Path(__file__).resolve())==q['controller_module'],'cold_Rs_controller_binding')
    for name,digest in q['assets'].items():
        require(Path(name).name==name and file_record(C/name)['sha256']==digest,
            'cold_Rs_asset_changed:'+name)
    require(file_record(Path(q['test_runtime']['path']))==q['test_runtime'],
        'cold_Rs_accepted_runtime_document_changed')
    require(q['controller_memory_bytes']==6*1024**3 and q['native_memory_bytes']==8*1024**3 and
        q['maximum_output_bytes']==12*1024**3 and q['minimum_free_bytes']==32*1024**3 and
        q['native_wall_seconds']==64800 and q['maximum_wall_seconds']==82800,
        'cold_Rs_explicit_operational_limits')
    group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[-1].lstrip('/')
    require((group/'memory.max').read_text().strip()==str(q['controller_memory_bytes']) and
        (group/'memory.swap.max').read_text().strip()=='0','cold_Rs_actual_controller_limits')
    total=q['controller_memory_bytes']+q['native_memory_bytes']
    pool=Reservations.open_existing(B/'resource-reservations.sqlite3');capacity=pool.inspect()['capacity']
    require(total<=capacity['memory_bytes'] and q['maximum_output_bytes']<=capacity['disk_bytes'] and
        shutil.disk_usage(B).free>=q['minimum_free_bytes']+q['maximum_output_bytes'],
        'cold_Rs_capacity_or_disk_admission')
    mem={k:int(v.split()[0])*1024 for k,v in [line.split(':',1)for line in Path('/proc/meminfo').read_text().splitlines()]}
    require(mem['MemAvailable']>=total+3*1024**3,'cold_Rs_host_memory_admission')
    O.mkdir()
    def write(path,value):
        return write_json_record(path,value,output_root=O)
    write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit'],
        executable=str(Path(sys.executable).resolve(strict=True))))
    log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
    lease=None;groups=[];started=time.monotonic();last=[0.]
    sdk=Path(q['sdk_source']);before=_source_snapshot(A,q['actor_commit']);closure=source_closure(sdk)
    require(closure==load(q['test_runtime']['path'])['source_closure'],'cold_Rs_accepted_SDK_changed')
    def guard(_=None):
        if time.monotonic()-last[0]<2:return
        last[0]=time.monotonic()
        require(time.monotonic()-started<q['maximum_wall_seconds'] and not(C/'cancel.request').exists(),
            'cold_Rs_wall_limit_or_cancel')
        require(shutil.disk_usage(B).free>=q['minimum_free_bytes'] and
            _allocated_output_bytes(O)<=q['maximum_output_bytes'],'cold_Rs_output_or_disk_floor')
        if lease is not None:pool.heartbeat(lease['token'],ttl_seconds=1200)
    try:
        lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in
            [(A,'read'),(C,'read'),(sdk,'read'),(Path(q['runtime_directory']),'read'),(O,'write')]],
            demands=dict(slots=1,memory_bytes=total,disk_bytes=q['maximum_output_bytes']),ttl_seconds=1200)
        write(O/'reservation.json',lease)
        original=load(C/'source-job.json');old_initial=load(C/'source-initial.json')
        job=declare_job(original,q['job_id'],load(C/'factor.json'));validate_job('train',job)
        write(O/'train-job.json',job)
        # Snapshot the Console itself: the accepted native-test manifest names
        # a different executable and cannot stand in for its runtime identity.
        inherited=load(q['test_runtime']['path'])
        with applied_loader_environment(inherited):
            runtime=snapshot(sdk,Path(q['runtime_directory'])/'NeuroModelerConsole',
                Path(q['runtime_directory'])/'NeuroModelerConsole.ini',Path(q['build_cache']))
        write(O/'console-runtime.json',runtime)
        def native(phase,mode,job_path,wall):
            P=O/phase;P.mkdir()
            progress=O/'progress.pending.json';write(progress,dict(phase=phase,wall_seconds=time.monotonic()-started))
            os.replace(progress,O/'progress.json');groups.append(P/'process/contained')
            with applied_loader_environment(runtime):
                result=execute(runtime,['--app-ini',runtime['app_ini']['path'],'--timelearner-'+mode,str(job_path),
                    '--timelearner-output',str(P/'native')],Path(q['runtime_directory']),P/'process',wall,
                    memory_bytes=q['native_memory_bytes'],tasks=64,cooperative_capture=True,
                    cancel_file=C/'cancel.request',monitor=guard)
            write(P/'process-result.json',result)
            require(result['all_processes_closed'] and result.get('runtime_provenance')=='loaded_files_captured',
                'cold_Rs_native_closure_or_capture:'+phase)
            if mode!='train':require(result['execution']=='completed','cold_Rs_native_readiness_failed:'+phase)
            return P,result
        P,_=native('preflight','preflight',O/'train-job.json',900)
        write(P/'audit.json',audit_execution('preflight',P/'native',job))
        initial=load(P/'native/initial-state.json')
        require(initial['training_started']is False and initial['dynamics_checkpoint']is False and
            initial['identity']['sha256']==old_initial['identity']['sha256'] and
            initial['parameters']==old_initial['parameters'],'cold_Rs_effective_initial_graph_changed')
        nodes=initial['identity']['model']['nodes']
        require(not any(n['path']=='$.LTMembrane'or'.LTMembrane.'in n['path']for n in nodes) and
            all(n['frequency_hz']=='2000'for n in nodes),'cold_Rs_effective_frequency_or_LT_changed')
        write(O/'cold-start-accepted.json',dict(initial=file_record(P/'native/initial-state.json'),
            initial_model_revision=initial['identity']['sha256'],old_reference_or_trained_state_imported=False))
        del initial;gc.collect()
        for index in range(4):
            probe=prepare_job(job,index,q['job_id']+'/readiness/'+str(index),maximum_wall_seconds=180)
            path=O/('readiness-'+str(index)+'-job.json');write(path,probe)
            P,_=native('reference-readiness-'+str(index),'probe',path,300)
            audit=audit_execution('probe',P/'native',probe);write(P/'audit.json',audit)
            require(audit['observation_complete']and audit['observation_valid'],
                'cold_Rs_assigned_reference_not_ready:'+str(index))
            del probe,audit;gc.collect()
        P,result=native('train','train',O/'train-job.json',q['native_wall_seconds'])
        snapshots=[]
        for path in sorted((P/'native').glob('train_physical_model_data*.json')):
            audit=audit_physical_model_data(load(path))
            snapshots.append(dict(file=file_record(path),audit=audit))
        require(snapshots,'cold_Rs_physical_snapshot_missing_after_train')
        write(O/'physical-snapshots.json',dict(snapshots=snapshots,source_execution=result['execution'],
            diagnostic_only=True,full_history_audit_complete=False,scientific_verdict=None))
        require(_source_snapshot(A,q['actor_commit'])==before and source_closure(sdk)==closure,
            'cold_Rs_code_or_SDK_changed')
        guard()
        write(O/'terminal.json',dict(controller_execution='completed',Native_execution=result['execution'],
            physical_snapshots=len(snapshots),physical_snapshot_audit=file_record(O/'physical-snapshots.json'),
            all_Native_groups_closed=True,new_cold_Train_attempts=1,
            full_history_audit_complete=False,recognition_complete=False,primary_publication_complete=False,
            original_training_outcome_unchanged=True,scientific_verdict=None))
    except BaseException as error:
        write(O/'failure.json',dict(reason=repr(error),traceback=traceback.format_exc(),no_automatic_Native_retry=True))
        raise
    finally:
        if lease is not None and all(not(p/'request.json').exists()or inspect(p)['all_processes_closed']for p in groups):
            pool.release(lease['token'],note='Cold attempt and all owned native groups closed; files retained for separate audit/evaluation.')


if __name__=='__main__':
    sys.dont_write_bytecode=True
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('request',type=Path)
    run(parser.parse_args().request)
