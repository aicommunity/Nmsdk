"""Resume the unchanged fifty-case P6 using saved Native and pinned readers."""
import argparse
from contextlib import redirect_stdout
from datetime import datetime, timezone
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import traceback
import uuid

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('P6_recovery_bootstrap',
    Path(__file__).with_name('p6_frozen_reader_bootstrap.py'))
boot = importlib.util.module_from_spec(spec);spec.loader.exec_module(boot)
OLD = boot.DATA/'Experiments/local-p6-group-matrix-41f4f1c4-execution-01'
OUT = boot.DATA/'Experiments/local-p6-group-matrix-41f4f1c4-execution-02'
CONTROL = Path(r'C:\Projects\nmsdk-axone-control\lineage-evaluation-v5-matrix-control-02')
RUNTIME = boot.DATA/'Runtime/41f4f1c4-execution-01'
BUILD_CACHE = Path(r'C:\Projects\nmsdk-axone-builds\41f4f1c4-release-01\CMakeCache.txt')


def load_matrix():
    path = boot.FROZEN_ROOT/boot.SCRIPTS/'run_local_evaluation_group_batch.py'
    spec = importlib.util.spec_from_file_location('P6_frozen_recovery_matrix', path)
    module = importlib.util.module_from_spec(spec);sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def current_owner():
    command = ('$ErrorActionPreference="Stop";[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false);'
        '$p=Get-CimInstance Win32_Process -Filter "ProcessId='+str(os.getpid())+'";'
        '@{process_id=[int]$p.ProcessId;process_creation_utc=$p.CreationDate.ToUniversalTime().ToString("o")}|ConvertTo-Json -Compress')
    p = subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',command],
                       capture_output=True, timeout=30)
    boot.need(p.returncode == 0, 'owner_CIM_failed')
    return json.loads(p.stdout.decode('utf-8-sig'))


def preflight(producer):
    boot.published(producer)
    boot.need(boot.git(boot.CACHE, 'show', producer+':'+boot.SCRIPTS+Path(__file__).name) ==
              Path(__file__).read_bytes(), 'unpublished_recovery_controller')
    boot.pin_packages()
    module = load_matrix()
    args = SimpleNamespace(source_root=boot.FROZEN_ROOT, root_commit=boot.FROZEN_COMMIT,
        data_root=boot.DATA, runtime=RUNTIME, cache=BUILD_CACHE, output=OUT,
        resume=True, summary_number=2, condition_id='span25_uniform_managed')
    context = module.p.context(args)
    boot.need(RUNTIME.is_dir() and BUILD_CACHE.is_file() and not OUT.exists() and not CONTROL.exists(),
              'fresh_recovery_and_existing_runtime_required')
    old_pointer_path = boot.DATA/'Seals'/OLD.name/'pointer.archive.json'
    with redirect_stdout(io.StringIO()):
        context.seal.verify(argparse.Namespace(data_root=boot.DATA, archive_id=module.h.ARCHIVE,
            verify_pointer=old_pointer_path, maximum_bytes=module.p.META, maximum_files=10000))
    old_pointer = module.h.read(old_pointer_path);old = module.h.read(OLD/'result.json')
    boot.need(old_pointer['status']['analysis_complete'] is False and old['root_commit'] == boot.FROZEN_COMMIT and
        old['finished'] is True and old['evaluation_matrix_complete'] is False and old['cases'] == [] and
        len(old['native_groups']) == 1 and old['native_groups'][0]['span_ms'] == 25,
        'preserved_failed_matrix_scope')
    group = old['native_groups'][0]
    path = Path(group['group_pointer']['path'])
    boot.need(module.native_group.verify(context.data, path, context.seal, boot.FROZEN_COMMIT, context.source) == group,
              'preserved_ten_native_group_changed')
    accepted = module.serial.complete(context, 'span25_hetero_activity_frozen', boot.FROZEN_COMMIT)
    boot.need(accepted is not None, 'first_full_independent_reader_not_accepted')
    original_owner = boot.DATA/'Reviews/p6-frozen-reader-bootstrap-owner-01/result.json'
    closed = module.h.read(original_owner)
    boot.need(closed['returncode'] == 0 and closed['all_processes_closed'] is True and
              not closed['descendants_terminated'], 'first_reader_outer_job_not_closed')
    boot.need(not (context.data/'Locks/native-worker.lock.group-active.json').exists(), 'unresolved_owned_group')
    module.serial.guard(context, OUT)
    return module, args, context, old, old_pointer_path, accepted


def run(producer, check_only):
    module, args, context, old, previous_pointer, first = preflight(producer)
    proof = {'kind':'axone_P6_frozen_matrix_recovery_preflight','analysis_complete':True,
        'producer_commit':producer,'frozen_commit':boot.FROZEN_COMMIT,'preserved_native_cases':10,
        'first_independent_reader_accepted':True,'models_executed_by_preflight':False,
        'new_output':str(OUT),'first_case':first}
    if check_only:
        print(json.dumps(proof));return 0
    CONTROL.mkdir()
    owner = current_owner()
    launch = dict(owner, kind='axone_P6_frozen_matrix_recovery_launch', schema_version=1,
        root_commit=boot.FROZEN_COMMIT, controller_source_commit=producer,
        control_root_commit='5a7068e2e8954cc627474e32cb85e2cb02e809a8',
        target_native_parallelism=10, reader_parallelism=1, output=str(OUT),
        previous_control='lineage-evaluation-v5-matrix-control-01', previous_native_replayed=False)
    (CONTROL/'launch.json').write_bytes(module.e.encoded(launch))
    state = dict(kind='axone_lineage_evaluation_recovery_matrix', schema_version=1,
        root_commit=boot.FROZEN_COMMIT, process_id=os.getpid(), build_complete=True,
        phase='executing_five_ten_worker_groups', started_utc=datetime.now(timezone.utc).isoformat(),
        finished=False, complete=False, evaluation_matrix_complete=False, new_training=False,
        controller_source_commit=producer, target_native_parallelism=10, reader_parallelism=1)
    def save():(CONTROL/'state.json').write_bytes(module.e.encoded(state))
    save()
    try:
        with module.p.exclusive_dispatch(module.p.CONTROL/('local-p6-matrix-'+boot.FROZEN_COMMIT+'.lock')):
            OUT.mkdir()
            ticket = context.pool.reserve('local-p6-group-matrix-41f4f1c4-recovery02-metadata',
                'local_p6_group_matrix', boot.FROZEN_COMMIT, module.p.META, str(uuid.uuid4()), purpose='analysis')
            (OUT/'recovery-original-failed-result.json').write_bytes((OLD/'result.json').read_bytes())
            initial = dict(old, metadata_ticket={'path':str(ticket), **module.record(ticket)})
            (OUT/'result.json').write_bytes(module.e.encoded(initial))
            proof.update(previous_matrix_pointer={'path':str(previous_pointer), **module.record(previous_pointer)},
                original_failed_result_record=module.record(OLD/'result.json'), bootstrap_entry=str(Path(boot.__file__)),
                bootstrap_record=module.record(Path(boot.__file__)), controller_record=module.record(Path(__file__)))
            (OUT/'recovery-preflight.json').write_bytes(module.e.encoded(proof))
            original = module.run_child
            def child(command, stem, *rest):
                pipeline = str(boot.FROZEN_ROOT/boot.SCRIPTS/boot.ENTRIES['pipeline'])
                if len(command) > 4 and command[4] == pipeline:
                    command = [sys.executable,'-I','-S','-B',str(Path(boot.__file__)),
                        '--producer-commit',producer,'--entry','pipeline','--',*command[5:]]
                return original(command, stem, *rest)
            module.run_child = child
            original_summary_worker = module.serial.OwnedWorker
            def summary_worker(**options):
                boot.need(Path(options['entry']).resolve(strict=True) ==
                    boot.FROZEN_ROOT/boot.SCRIPTS/boot.ENTRIES['summary'] and
                    options['python'] == sys.executable, 'unexpected_summary_entry')
                options = dict(options, entry=Path(boot.__file__).resolve(strict=True), arguments=[
                    '--producer-commit',producer,'--entry','summary','--',*options['arguments']])
                return original_summary_worker(**options)
            module.serial.OwnedWorker = summary_worker
            code = module.run(args, context, OUT)
        result = module.h.read(OUT/'result.json')
        state.update(finished=True, complete=code == 0 and result['evaluation_matrix_complete'] is True,
            evaluation_matrix_complete=code == 0 and result['evaluation_matrix_complete'] is True,
            finished_utc=datetime.now(timezone.utc).isoformat(), matrix_exit_code=code)
        save();return code
    except Exception:
        state.update(finished=True, complete=False, error=traceback.format_exc(),
                     finished_utc=datetime.now(timezone.utc).isoformat());save();raise


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--producer-commit', required=True)
    p.add_argument('--preflight-only', action='store_true')
    a = p.parse_args()
    return run(a.producer_commit, a.preflight_only)


if __name__ == '__main__':
    raise SystemExit(main())
