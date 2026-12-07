from pathlib import Path
import _thread
import argparse
import json
import os
import shutil
import sys
import threading
import traceback
sys.dont_write_bytecode = True

def load(p):
    return json.loads(Path(p).read_bytes())

def write(p, q):
    with Path(p).open('x', encoding='utf8') as f:
        json.dump(q, f, indent=2, allow_nan=False)
        f.write('\n')

def run(controls):
    c = Path(controls).resolve(strict=True)
    q = load(c / 'request.json')
    base = Path('/home/user/Nmsdk-experiments')
    out = Path(q['output'])
    source = Path(q['source'])
    assert c.parent == base / 'requests' and out.parent == base / 'readbacks' and (not out.exists())
    out.mkdir()
    sys.path.insert(0, str(source))
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot, _allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.validation import run_suite
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    write(out / 'owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(')', 1)[1].split()[19], boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    pool = Reservations.open_existing(base / 'resource-reservations.sqlite3')
    io = Reservations.open_existing(base / 'report-reservations.sqlite3')
    lease = thread = None
    stop = threading.Event()
    errors = []

    def guard():
        state = pool.inspect()
        assert not errors and (not (out / 'cancel.request').exists())
        assert state['available']['memory_bytes'] >= q['memory_bytes'] and state['available']['disk_bytes'] >= q['maximum_output_bytes']
        assert shutil.disk_usage(base).free >= q['minimum_free_bytes'] and _allocated_output_bytes(out) <= q['maximum_output_bytes']
    try:
        guard()
        lease = io.reserve(q['job_id'], [dict(path=str(p), access=a) for p, a in [(source, 'read'), (c, 'read'), (out, 'write'), (base / 'bounded-primary-io', 'write')]], ttl_seconds=600)
        write(out / 'reservation.json', lease)

        def watched():
            while not stop.wait(10):
                try:
                    guard()
                    io.heartbeat(lease['token'], ttl_seconds=600)
                except BaseException as e:
                    errors.append(str(e))
                    _thread.interrupt_main()
                    return
        thread = threading.Thread(target=watched, daemon=True)
        thread.start()
        before = _source_snapshot(source, q['source_commit'])
        write(out / 'source-before.json', before)
        suite = load(c / 'suite.json')
        assert file_record(c / 'suite.json')['sha256'] == q['suite_sha256']
        assert len(suite['expected_test_ids']) == q['expected_tests'] == 50
        result = run_suite(suite, {}, out / 'validation')
        write(out / 'validation-result.json', result)
        after = _source_snapshot(source, q['source_commit'])
        assert before == after
        write(out / 'source-after.json', after)
        guard()
        assert result['executed_tests'] == 50
        passed = result['assertion_status'] == 'passed' and (not result['failures']) and (not result['errors']) and (not result['skipped'])
        write(out / 'terminal.json', dict(execution='completed', assertion_status='passed' if passed else 'failed', executed_tests=result['executed_tests'], failures=result['failures'], errors=result['errors'], skipped=result['skipped'], source_unchanged=True, metadata_and_failure_contracts_only=True, native_execution_verified=False, scientific_verdict=None))
        if not passed:
            raise RuntimeError('declared_python_assertions_failed')
    except BaseException as e:
        write(out / 'failure.json', dict(error=str(e), traceback=traceback.format_exc(), monitor_errors=errors, scientific_verdict=None))
        raise
    finally:
        stop.set()
        if thread is not None:
            thread.join(12)
        if lease is not None:
            io.release(lease['token'], note='Declared metadata/failure Python checks closed; no native model process launched.')
if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--controls', required=True)
    run(p.parse_args().controls)
