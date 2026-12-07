"""Run declared cadence cases from a completed, frozen physical evaluation.

Uses the existing scientific protocol and native runner. An isolated output
filesystem can have its own disk lease; the host CPU/RAM/slot lease remains
mandatory. This operation neither trains nor selects a threshold.
"""
from pathlib import Path
import argparse
import gc
import json
import os
import re
import shutil
import subprocess
import threading
import time
import traceback

from .native_evidence import load, require
from .runtime import file_record, source_closure
from .owned_python_job import _source_snapshot, _allocated_output_bytes
from .resource_reservations import Reservations, coalesce_resource_requests
from .generated_metadata import write_json_record
from .contained_process import inspect
from .native_pipeline_worker import audit_run_manifest, run_job
from .physical_model_data_evidence import audit_physical_model_data
from .frozen_physical_iti_study import declare_job, condition
from .linux_frozen_physical_followups import CADENCE_PHASES
from .job_source_transport import TRANSPORT

GIB = 1024**3
TOOL_ROOT = Path(__file__).resolve().parents[3]
FIELDS = set(('kind schema_version job_id execution_root output_root output_registry '
    'tool_commit sdk_source runtime source_manifest model model_revision threshold '
    'source_catalogue original_training_outcome execution_phases minimum_controller_free_bytes '
    'minimum_output_free_bytes maximum_output_bytes maximum_phase_output_bytes '
    'controller_disk_bytes maximum_wait_seconds maximum_campaign_seconds '
    'native_wall_seconds').split())


def _integer(value, minimum, maximum, reason):
    require(type(value) is int and minimum <= value <= maximum, reason)


def validate_request(value):
    require(type(value) is dict and set(value) == FIELDS and
            value['kind'] == 'timelearner_frozen_cadence_campaign' and
            type(value['schema_version']) is int and value['schema_version'] == 1,
            'cadence_campaign_request_schema')
    require(type(value['job_id']) is str and
            re.fullmatch('[a-z0-9][a-z0-9_-]{0,89}', value['job_id']) is not None,
            'cadence_campaign_identity')
    for key in ('execution_root', 'output_root', 'sdk_source'):
        require(type(value[key]) is str and Path(value[key]).is_absolute(),
                'cadence_campaign_absolute_directory:'+key)
    for key in ('tool_commit', 'model_revision'):
        length = 40 if key == 'tool_commit' else 64
        require(type(value[key]) is str and re.fullmatch('[0-9a-f]{'+str(length)+'}', value[key]),
                'cadence_campaign_digest:'+key)
    for key in ('runtime', 'source_manifest', 'model', 'source_catalogue'):
        record = value[key]
        require(type(record) is dict and set(record) == {'path','size','sha256'} and
                type(record['path']) is str and Path(record['path']).is_absolute() and
                type(record['size']) is int and 0 < record['size'] <= 256*1024**2 and
                type(record['sha256']) is str and re.fullmatch('[0-9a-f]{64}',record['sha256']),
                'cadence_campaign_bound_source:'+key)
    require(type(value['threshold']) in (float,int) and
            0 < value['threshold'] < float('inf'), 'cadence_campaign_threshold')
    require(type(value['original_training_outcome']) is str and
            value['original_training_outcome'] in ('unknown_after_external_timeout',
                'budget_exhausted','invalid_observation','search_unresolved','external_stop','exact'),
            'cadence_campaign_original_outcome')
    selected = value['execution_phases']
    require(type(selected) is list and selected and len(set(selected)) == len(selected) and
            set(selected) <= set(CADENCE_PHASES), 'cadence_campaign_phases')
    require(value['output_registry'] is None or
            (type(value['output_registry']) is str and
             re.fullmatch('resource-reservations-[a-z0-9-]+[.]sqlite3',value['output_registry'])),
            'cadence_campaign_output_registry')
    for key in ('minimum_controller_free_bytes','minimum_output_free_bytes',
                'maximum_output_bytes','maximum_phase_output_bytes','controller_disk_bytes'):
        _integer(value[key],1,128*GIB,'cadence_campaign_disk_bound:'+key)
    require(value['maximum_phase_output_bytes'] <= value['maximum_output_bytes'],
            'cadence_campaign_phase_exceeds_whole')
    for key in ('maximum_wait_seconds','maximum_campaign_seconds'):
        _integer(value[key],1,7*86400,'cadence_campaign_wall_bound:'+key)
    require(type(value['native_wall_seconds']) is dict and
            set(value['native_wall_seconds']) == set(selected), 'cadence_campaign_case_wall_set')
    for seconds in value['native_wall_seconds'].values():
        _integer(seconds,1,36000,'cadence_campaign_case_wall_bound')
    return value


def declarations(original, runtime, run_id):
    """Freeze all32 designs, preserving the original graph and mathematical task."""
    rows = {}
    threshold = audit_physical_model_data(original['source_model_data'],frozen=True)['effective_threshold']
    for phase in CADENCE_PHASES:
        cadence, rotation, policy = phase.split('-')
        study = dict(rotation=int(rotation[1:]),cadence=cadence,
                     reset_policy='reset_per_trial' if policy == 'reset' else 'preserve_neuron_dynamics')
        job, design = declare_job(original,run_id+'/'+phase,**study)
        binding = condition(job,design,runtime,threshold=threshold)
        rows[phase] = dict(study=study,job_sha256=job['sha256'],design=design,binding=binding)
    require(len(rows) == 32 and len({r['binding']['condition_fingerprint'] for r in rows.values()}) == 32,
            'cadence_campaign_distinct_full_declaration')
    return rows


def commit_declaration(controls, declaration):
    """Record all scientific conditions in the existing private job Git first."""
    controls = Path(controls).resolve(strict=True)
    def git(*args):
        return subprocess.check_output(['git', '-C', str(controls), *args], stderr=subprocess.STDOUT)
    require(Path(git('rev-parse', '--show-toplevel').decode().strip()).resolve() == controls and
            not git('status', '--porcelain', '--untracked-files=all').strip(),
            'cadence_campaign_control_git_not_clean')
    parent = git('rev-parse', 'HEAD').decode().strip()
    record = write_json_record(controls/'declared-conditions.json', declaration,
                               output_root=controls)['file']
    git('add', '--', 'declared-conditions.json')
    git('-c', 'user.name=TimeLearner', '-c', 'user.email=timelearner@local',
        'commit', '-qm', 'Declare complete frozen cadence conditions before Native')
    require(not git('status', '--porcelain', '--untracked-files=all').strip(),
            'cadence_campaign_control_declaration_not_committed')
    return dict(parent_commit=parent, commit=git('rev-parse','HEAD').decode().strip(),
                declared_conditions=record, before_first_native_call=True)


def run(request_path):
    request_path = Path(request_path).resolve(strict=True)
    q = validate_request(load(request_path)); base = Path(q['execution_root'])
    controls = request_path.parent; meta = base/'readbacks'/q['job_id']
    output_parent = Path(q['output_root']); output = output_parent/q['job_id']
    require(os.name == 'posix' and base.resolve(strict=True) == base and
            controls == base/'requests'/q['job_id'] and TOOL_ROOT.is_relative_to(base) and
            output_parent.resolve(strict=True) == output_parent and
            not meta.exists() and not output.exists(), 'cadence_campaign_local_scope')
    same = base.stat().st_dev == output_parent.stat().st_dev
    require(same == (q['output_registry'] is None), 'cadence_campaign_filesystem_lease_scope')
    before = _source_snapshot(TOOL_ROOT,q['tool_commit'])
    request_record = file_record(request_path)
    pool = Reservations.open_existing(base/'resource-reservations.sqlite3')
    waiting = time.monotonic()
    while pool.inspect()['reserved']['slots']:
        require(time.monotonic()-waiting < q['maximum_wait_seconds'] and
                not (controls/'cancel.request').exists(), 'cadence_campaign_real_slot_wait')
        time.sleep(5)
    demand = q['maximum_output_bytes']+q['controller_disk_bytes'] if same else q['controller_disk_bytes']
    require(shutil.disk_usage(base).free >= q['minimum_controller_free_bytes']+demand and
            shutil.disk_usage(output_parent).free >= q['minimum_output_free_bytes']+q['maximum_output_bytes'],
            'cadence_campaign_disk_admission')
    runtime = load(Path(q['runtime']['path']))
    require(file_record(Path(q['runtime']['path'])) == q['runtime'],
            'cadence_campaign_runtime_changed_before_reservation')
    resources = [(TOOL_ROOT,'read'),(controls,'write'),(Path(q['sdk_source']),'read'),
        (Path(runtime['executable']['path']).parent,'read'),
        (Path(q['runtime']['path']).parent,'read'),(Path(q['source_manifest']['path']).parent,'read'),
        (Path(q['model']['path']).parent,'read'),(Path(q['source_catalogue']['path']).parent,'read'),
        (meta,'write')]
    # The host ledger owns CPU/RAM/slot and only its actual filesystem writes.
    # A separate volume's writer belongs exclusively to its disk-only lease.
    if same:
        resources.append((output,'write'))
    lease = pool.reserve(q['job_id'],coalesce_resource_requests([
        dict(path=str(p),access=a) for p,a in resources]),ttl_seconds=1200,
        demands=dict(slots=1,memory_bytes=10*GIB,disk_bytes=demand))
    volume = disk_lease = None; stop = threading.Event(); errors = []
    current = [None]; started = time.monotonic(); lock = threading.Lock(); checked = [0.]
    def write(path,value): return write_json_record(path,value,output_root=meta)['file']
    try:
        if not same:
            volume = Reservations.open_existing(base/q['output_registry'])
            disk_lease = volume.reserve(q['job_id']+'-outputs',[
                dict(path=str(output),access='write')],ttl_seconds=1200,
                demands=dict(disk_bytes=q['maximum_output_bytes']))
        meta.mkdir();
        if output != meta: output.mkdir()
        write(meta/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],
            boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),calculation_output=str(output)))
        def guard(state=None):
            now = time.monotonic()
            if state is not None and now-checked[0] < 2:
                return
            checked[0] = now
            require(not errors,'cadence_campaign_watchdog_failed:'+repr(errors))
            require(time.monotonic()-started < q['maximum_campaign_seconds'] and
                    not (controls/'cancel.request').exists(), 'cadence_campaign_wall_or_cancel')
            require(shutil.disk_usage(base).free >= q['minimum_controller_free_bytes'] and
                    shutil.disk_usage(output_parent).free >= q['minimum_output_free_bytes'], 'cadence_campaign_disk_floor')
            total = _allocated_output_bytes(output)
            if output != meta:
                require(_allocated_output_bytes(meta) <= q['controller_disk_bytes'], 'cadence_campaign_controller_bound')
            require(total <= q['maximum_output_bytes'], 'cadence_campaign_output_bound')
            if current[0] is not None and current[0].exists():
                require(_allocated_output_bytes(current[0]) <= q['maximum_phase_output_bytes'], 'cadence_campaign_phase_bound')
            with lock:
                pool.heartbeat(lease['token'],ttl_seconds=1200)
                if disk_lease: volume.heartbeat(disk_lease['token'],ttl_seconds=1200)
        def watch():
            while not stop.wait(10):
                try: guard()
                except BaseException as error:
                    errors.append(dict(reason=repr(error),traceback=traceback.format_exc()))
                    import _thread
                    _thread.interrupt_main()
                    return
        thread = threading.Thread(target=watch,daemon=True); thread.start()
        for key in ('runtime','source_manifest','model','source_catalogue'):
            require(file_record(Path(q[key]['path'])) == q[key], 'cadence_campaign_source_changed:'+key)
        catalogue = load(Path(q['source_catalogue']['path']))
        require(catalogue.get('original_training_outcome',catalogue.get('source_training_outcome')) ==
                q['original_training_outcome'], 'cadence_campaign_original_outcome_catalogue_mismatch')
        require(source_closure(Path(q['sdk_source'])) == runtime['source_closure'], 'cadence_campaign_compiled_source_changed')
        source = Path(q['source_manifest']['path']); proof = audit_run_manifest(source); manifest = load(source)
        require(proof['run_evidence_consistent'] and manifest['operation'] == 'physical-model-evaluate' and
                manifest['execution'] == 'completed' and manifest['validity'] == 'valid' and
                manifest['analysis']['frozen_model_verified'] and len(manifest['analysis']['metrics']['trials']) == 8 and
                inspect(source.parent/'process/contained')['all_processes_closed'], 'cadence_campaign_frozen_source_not_closed')
        original = load(source.parent/'native/job.json'); model = original['source_model_data']
        require(load(Path(q['model']['path'])) == model and model['model_revision'] == q['model_revision'] and
                audit_physical_model_data(model,frozen=True)['effective_threshold'] == q['threshold'],
                'cadence_campaign_model_or_threshold_changed')
        all_cases = declarations(original,runtime,q['job_id'])
        declaration = dict(all_conditions=all_cases,declared_conditions=32,
            execution_phases=q['execution_phases'],not_selected_phases=[p for p in CADENCE_PHASES if p not in q['execution_phases']],
            source_manifest=q['source_manifest'],source_catalogue=q['source_catalogue'],source_manifest_audit=proof,
            original_training_outcome=q['original_training_outcome'],new_Train=False,new_threshold_selection=False,
            actual_output=str(output),separate_output_disk_lease=not same,scientific_verdict=None)
        binding = commit_declaration(controls, declaration)
        write(meta/'declaration.json',dict(**declaration,control_git=binding))
        results=[]
        for phase in q['execution_phases']:
            guard(); declared=all_cases[phase]
            job,design=declare_job(original,q['job_id']+'/'+phase,**declared['study'])
            require(job['sha256']==declared['job_sha256'] and design==declared['design'], 'cadence_campaign_declaration_changed')
            directory=output/phase;directory.mkdir();current[0]=directory
            job_path=directory/'job.json'
            with job_path.open('x',encoding='utf8') as stream:
                json.dump(job,stream,indent=2,allow_nan=False);stream.write('\n');stream.flush();os.fsync(stream.fileno())
            progress=dict(phase=phase,completed_cases=len(results),calculation_output=str(output))
            temp=meta/'progress.pending'
            with temp.open('x',encoding='utf8') as stream:json.dump(progress,stream)
            os.replace(temp,meta/'progress.json')
            result=run_job('physical-model-evaluate',job_path,Path(q['model']['path']),Path(q['runtime']['path']),
                directory/'run',q['native_wall_seconds'][phase],process_policy=dict(kind='timelearner_native_process_policy',
                    schema_version=1,backend='bound_cgroup',memory_bytes=8*GIB,tasks=64,cooperative_capture=True),
                job_source_transport=TRANSPORT,monitor=guard)
            require(result['execution']=='completed' and result['validity']=='valid' and
                    result['analysis']['frozen_model_verified'] and len(result['analysis']['metrics']['trials'])==8 and
                    inspect(directory/'run/process/contained')['all_processes_closed'], 'cadence_campaign_complete_case_required')
            row=dict(phase=phase,execution='completed',validity='valid',counts=result['analysis']['metrics']['pooled_counts'],
                condition_fingerprint=declared['binding']['condition_fingerprint'],native_manifest=file_record(directory/'run/run-manifest.json'),
                native_directory=str(directory/'run/native'),model_revision=q['model_revision'],threshold=q['threshold'],
                original_training_outcome=q['original_training_outcome'],new_Train=False,new_threshold_selection=False)
            write(meta/(phase+'-result.json'),row);results.append(row);del job,result;gc.collect()
        require(file_record(request_path)==request_record and file_record(Path(q['model']['path']))==q['model'] and
                _source_snapshot(TOOL_ROOT,q['tool_commit'])==before and source_closure(Path(q['sdk_source']))==runtime['source_closure'],
                'cadence_campaign_final_sources_changed')
        write(meta/'terminal.json',dict(execution='completed',validity='valid',rows=results,
            completed_cases=len(results),declared_conditions=32,unexecuted_phases=[p for p in CADENCE_PHASES if p not in q['execution_phases']],
            model_revision=q['model_revision'],threshold=q['threshold'],original_training_outcome=q['original_training_outcome'],
            new_Train=False,new_threshold_selection=False,actual_output=str(output),control_git=binding,full_primary_archival_pending=True,
            visual_QA_pending=True,full_mode_matrix_accepted=False,scientific_verdict=None))
    except BaseException as error:
        if meta.exists():write(meta/'failure.json',dict(reason=repr(error),traceback=traceback.format_exc(),
            completed_cases=[p.stem.removesuffix('-result') for p in meta.glob('*-result.json')],
            actual_output=str(output),source_files_retained=True,no_automatic_retry=True))
        raise
    finally:
        stop.set()
        if 'thread' in locals():thread.join(15)
        closed = current[0] is None or not(current[0]/'run/process/contained/request.json').exists() or inspect(current[0]/'run/process/contained')['all_processes_closed']
        if closed:
            if disk_lease:volume.release(disk_lease['token'],note='Frozen cadence campaign output ownership ended; files retained.')
            pool.release(lease['token'],note='Frozen cadence campaign ended; all owned native groups closed.')


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--request',required=True,type=Path)
    run(parser.parse_args(argv).request)


if __name__=='__main__':main()
