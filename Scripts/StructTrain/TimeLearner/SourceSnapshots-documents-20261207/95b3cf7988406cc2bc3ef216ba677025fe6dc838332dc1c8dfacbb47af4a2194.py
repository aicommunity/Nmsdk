"""Finish disjoint, preregistered batches using the existing frozen runner.

This coordinator does not calculate the neuron or select a threshold. It waits
for the exact preceding owner to close, then invokes the unchanged scientific
protocol with the original condition fingerprints and per-batch disk limits.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import os
import sys
import time
import traceback


def load(path):
    return json.loads(Path(path).read_bytes())


def write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')


def bound_file(record):
    path = Path(record['path']).resolve(strict=True)
    assert path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == record['sha256'], 'batch_bound_file_changed'
    return path


def owner_live(owner):
    if owner['boot_id'] != Path('/proc/sys/kernel/random/boot_id').read_text().strip():
        return False
    proc = Path('/proc') / str(owner['pid'])
    try:
        fields = (proc/'stat').read_text().rsplit(')', 1)[1].split()
    except (FileNotFoundError, ProcessLookupError):
        return False
    return fields[19] == str(owner['start_ticks']) and fields[0] != 'Z'


def run(controls):
    controls = Path(controls).resolve(strict=True)
    q = load(controls/'request.json')
    assert sys.platform == 'linux' and q['kind'] == 'timelearner_linux_frozen_matrix_batches' and q['schema_version'] == 1
    base = Path('/home/user/timelearner-refactor')
    assert controls.parent == base/'requests'
    out = Path(q['output'])
    assert out.parent == base/'readbacks' and not out.exists()
    out.mkdir()
    write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    sys.dont_write_bytecode = True
    sys.path.insert(0, q['actor'])
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    from Scripts.StructTrain.TimeLearner.linux_frozen_physical_followups import CADENCE_PHASES

    result_module = bound_file(q['summary_module'])
    spec = importlib.util.spec_from_file_location('frozen_matrix_results_bound', result_module)
    summary = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(summary)
    runner_file = bound_file(q['runner'])
    spec = importlib.util.spec_from_file_location('linux_frozen_matrix_bound', runner_file)
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    previous = q['previous']
    assert Path(previous['output']).parent == base/'readbacks'
    old = load(bound_file(previous['request']))
    fingerprint_files = previous['condition_files']
    assert set(fingerprint_files) == set(CADENCE_PHASES)
    fingerprints = {p:load(bound_file(r))['condition_fingerprint'] for p,r in fingerprint_files.items()}
    common = ['actor', 'actor_commit', 'source_manifest', 'source_comparison', 'model_revision', 'threshold', 'sdk_source', 'runtime_manifest', 'minimum_free_bytes', 'maximum_new_bytes']
    partition = list(old['execution_phases'])
    batch_requests = []
    for item in q['batches']:
        c = Path(item['controls']).resolve(strict=True)
        assert c.parent == base/'requests' and c != controls
        request = load(bound_file(item['request']))
        assert Path(item['request']['path']) == c/'request.json'
        assert all(request[k] == old[k] for k in common), 'batch_common_conditions_changed'
        assert request['expected_condition_fingerprints'] == fingerprints
        assert request['coordinator_source']['sha256'] == q['runner']['sha256']
        assert bound_file(item['worker']) == c/'worker.py'
        assert item['worker']['sha256'] == q['runner']['sha256']
        partition += request['execution_phases']
        batch_requests.append((c, request))
    assert len(partition) == len(set(partition)) == len(CADENCE_PHASES) and set(partition) == set(CADENCE_PHASES), 'batch_partition_must_cover_each_original_condition_once'
    write(out/'declaration.json', dict(full_condition_count=len(CADENCE_PHASES), original_fingerprints=fingerprints,
        batch_rotations=[r['batch_rotations'] for _,r in batch_requests], training_performed=False, threshold_selected=False))
    try:
        started = time.monotonic()
        while True:
            assert time.monotonic() - started < q['maximum_previous_wait_seconds'], 'previous_batch_wait_timeout'
            assert not (out/'cancel.request').exists(), 'batch_chain_cancel_requested'
            p = Path(previous['output'])
            if not owner_live(previous['owner']):
                assert (p/'terminal.json').is_file(), 'previous_owner_closed_without_terminal'
                terminal = load(p/'terminal.json')
                assert terminal['execution'] == 'completed' and terminal['validity'] in ('valid', 'partial')
                assert terminal['execution_phases'] == old['execution_phases']
                assert {r['phase'] for r in terminal['rows']} == set(old['execution_phases'])
                observed = summary.summarize([(r['phase'],r) for r in terminal['rows']], old['execution_phases'])
                for phase in old['execution_phases']:
                    group = p/phase/'run/process/contained'
                    if (group/'request.json').exists():
                        assert inspect(group)['all_processes_closed'], 'previous_native_group_not_closed'
                write(out/'previous-closed.json', dict(owner=previous['owner'], terminal_sha256=hashlib.sha256((p/'terminal.json').read_bytes()).hexdigest(), result_summary=observed, all_owned_native_groups_closed=True))
                break
            time.sleep(10)
        rows = []
        for c, request in batch_requests:
            assert not (out/'cancel.request').exists(), 'batch_chain_cancel_requested'
            pending = out/'progress.pending'
            write(pending, dict(stage='frozen-evaluation-batch', controls=str(c), rotations=request['batch_rotations'], completed_new_batches=len(rows)))
            os.replace(pending, out/'progress.json')
            streams = sys.stdout, sys.stderr
            try:
                runner.run(c)
            finally:
                log = sys.stdout
                sys.stdout, sys.stderr = streams
                if log not in streams:
                    log.close()
            terminal = load(Path(request['controller_output'])/'terminal.json')
            assert terminal['execution'] == 'completed'
            item = dict(controls=str(c), output=request['controller_output'], summary=summary.summarize([(r['phase'],r) for r in terminal['rows']],request['execution_phases']))
            rows.append(item)
            write(out/('batch-'+str(request['matrix_batch_index'])+'-closed.json'), item)
        write(out/'terminal.json',dict(execution='completed',new_batches=rows,training_performed=False,threshold_selected=False,
            full_primary_archival_pending=True,temporal_figures_pending=True,full_mode_matrix_accepted=False,scientific_verdict=None))
    except BaseException as error:
        write(out/'failure.json',dict(error=str(error),traceback=traceback.format_exc(),scientific_verdict=None))
        raise


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--controls',required=True)
    controls = Path(parser.parse_args().controls)
    try:
        run(controls)
    except BaseException as error:
        q = load(controls/'request.json')
        out = Path(q['output'])
        if out.parent == Path('/home/user/timelearner-refactor/readbacks') and out.is_dir() and not (out/'failure.json').exists():
            write(out/'failure.json',dict(error=str(error),traceback=traceback.format_exc(),scientific_verdict=None))
        raise


if __name__ == '__main__':
    main()
