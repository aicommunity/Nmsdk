"""One-off Elder closed-summary extraction. No model execution and no archive writes.

Prepared only; run remotely inside an owned MemoryMax=1G unit after Root review.
The existing production artifact-IO registry admits the read before its 222MB scan.
This is a selected-field reader, NOT a full primary-history or certificate audit.
"""
import argparse
import datetime
import hashlib
import json
import mmap
import os
from pathlib import Path
import re
import resource
import sqlite3
import subprocess
import sys

sys.dont_write_bytecode = True
SOURCE = Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner/Cold-mode-matrix-Rs-quota-fr1392/candidate-Classic-Rs/native/train_stopped_summary.json')
SIZE = 222297415
SHA = '9a0c8825718ac9e549ed441ea69d403627b9af7850f95613d4116460f13115ae'
ACTOR = Path('/home/user/timelearner-refactor/operators/native-sdk-external-disk-fr1327')
ACTOR_HEAD = 'e3f66894a12b77327b50144b7c854d9c53b7932c'
REGISTRY = Path('/home/user/timelearner-refactor/artifact-io-reservations.sqlite3')
OUT_PARENT = Path('/home/user/timelearner-refactor/readbacks')
MEMORY = 1024**3
MAX_OUTPUT = 2 * 1024**2
STRING_OR_BRACE = re.compile(rb'"(?:[^"\\]|\\.)*"|[{}\[\]]')
STRING = re.compile(rb'"(?:[^"\\]|\\.)*"')
SPACE = re.compile(rb'\s*')
ATOM = re.compile(rb'[^\s,}\]]+')
WANTED = {
    'kind', 'schema_version', 'reason', 'outcome', 'state', 'state_kind',
    'model_state_kind', 'model_epoch', 'actual_model_epoch', 'actual_model_revision',
    'model_revision', 'parameters', 'actual_parameters', 'accepted_parameters',
    'trained_inputs', 'reference_model_epoch', 'reference_model_revision',
    'applied_edits', 'search_probes', 'reference_probes', 'reference_complete',
    'tolerances', 'composite_counters', 'archive_counters', 'attempt_counters',
    'runtime_plan', 'configuration', 'terminal_policy', 'terminal_selection',
    'closed_boundary', 'session_attempt', 'transcript_model_epoch',
    'measurement_method', 'source_origin', 'terminal_event_sha256',
    'model_seconds', 'wall_seconds', 'elapsed_wall_seconds', 'maximum_wall_seconds',
    'maximum_model_seconds', 'maximum_group_wall_seconds', 'maximum_group_model_seconds',
    'input_index', 'input_id', 'timing_low', 'timing_high', 'amplitude_residual',
    'within_amplitude', 'within_timing', 'trial_id', 'anchor_trial_id',
    'measurement_group_id', 'anchor_group_id', 'full_parameters', 'parameter_change_cost',
}
DESCEND = {'historical_summary', 'controller_checkpoint', 'terminal_event',
           'terminal_journal', 'events', 'journal', 'candidates', 'rejections',
           'budget', 'budgets', 'counters', 'limits', 'terminal_boundary'}


class SelectedSummary:
    def __init__(self, data):
        self.data = data
        self.rows = []
        self.output_bytes = 0
        self.root_keys = []
        self.array_counts = {}

    def whitespace(self, position):
        return SPACE.match(self.data, position).end()

    def end(self, position):
        ch = self.data[position]
        if ch == 34:
            match = STRING.match(self.data, position)
            assert match is not None
            return match.end()
        if ch not in (123, 91):
            match = ATOM.match(self.data, position)
            assert match is not None
            return match.end()
        depth = 1
        for match in STRING_OR_BRACE.finditer(self.data, position + 1):
            token = self.data[match.start()]
            if token in (123, 91):
                depth += 1
            elif token in (125, 93):
                depth -= 1
                if depth == 0:
                    return match.end()
            assert depth <= 128, 'selected-reader nesting budget'
        raise ValueError('unterminated JSON container')

    def emit(self, path, begin, end):
        length = end - begin
        if length > 128 * 1024:
            row = dict(path=path, selected_value_exceeds_128KiB=True, value_bytes=length)
        else:
            row = dict(path=path, value=json.loads(self.data[begin:end]))
        self.output_bytes += len(json.dumps(row, ensure_ascii=False).encode('utf-8'))
        assert self.output_bytes <= MAX_OUTPUT, 'selected-reader output budget'
        self.rows.append(row)

    def walk(self, begin=0, path=()):
        begin = self.whitespace(begin)
        if self.data[begin] == 123:
            position = self.whitespace(begin + 1)
            seen = set()
            while self.data[position] != 125:
                keymatch = STRING.match(self.data, position)
                assert keymatch is not None
                assert keymatch.end() - position <= 4096
                key = json.loads(self.data[position:keymatch.end()])
                assert key not in seen and len(seen) < 65536
                seen.add(key)
                if not path:
                    self.root_keys.append(key)
                position = self.whitespace(keymatch.end())
                assert self.data[position] == 58
                value = self.whitespace(position + 1)
                child = (*path, key)
                if key in DESCEND and len(path) < 10:
                    finish = self.walk(value, child)
                else:
                    finish = self.end(value)
                    if key in WANTED:
                        self.emit(child, value, finish)
                position = self.whitespace(finish)
                if self.data[position] == 125:
                    break
                assert self.data[position] == 44
                position = self.whitespace(position + 1)
            return position + 1
        if self.data[begin] == 91:
            position = self.whitespace(begin + 1)
            count = 0
            while self.data[position] != 93:
                assert count < 8192, 'selected-reader array budget'
                finish = self.walk(position, (*path, count))
                count += 1
                position = self.whitespace(finish)
                if self.data[position] == 93:
                    break
                assert self.data[position] == 44
                position = self.whitespace(position + 1)
            self.array_counts['/'.join(map(str, path))] = count
            return position + 1
        return self.end(begin)


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--output', type=Path, required=True)
    args = args.parse_args()
    out = args.output
    assert out.is_absolute() and out.parent == OUT_PARENT and not out.exists()
    assert os.name == 'posix' and not SOURCE.is_symlink() and SOURCE.is_file()
    execution = json.loads((SOURCE.parent/'execution.json').read_bytes())
    assert execution['attempt_id'] == 'Cold-mode-matrix-Rs-quota-fr1392/candidate-Classic-Rs'
    assert execution['training_outcome'] == 'budget_exhausted' and not execution['completed_boundary']
    assert execution['native_execution_counts']['native_trials'] == 299
    assert execution['terminal_boundary']['actual_model_epoch'] == 21
    closed = json.loads((SOURCE.parent.parent/'process/result.json').read_bytes())
    assert closed['execution'] == 'completed' and closed['all_processes_closed']
    available = int(next(line.split()[1] for line in Path('/proc/meminfo').read_text().splitlines()
                         if line.startswith('MemAvailable:'))) * 1024
    assert available >= 4 * 1024**3, 'current Elder OS headroom insufficient'
    disk = os.statvfs(OUT_PARENT)
    assert disk.f_bavail * disk.f_frsize >= 1024**3 + 4 * 1024**2, 'primary disk floor'
    primary_path = Path('/home/user/timelearner-refactor/resource-reservations.sqlite3')
    connection = sqlite3.connect(primary_path.as_uri()+'?mode=ro', uri=True, timeout=10)
    try:
        connection.execute('BEGIN')
        policy = dict(connection.execute('SELECT key,value FROM metadata'))
        capacity = json.loads(policy['capacity'])
        demands = [json.loads(row[0]) for row in connection.execute("SELECT demands FROM leases WHERE state='held'")]
        reserved = {k: sum(row[k] for row in demands) for k in capacity}
        headroom = {k: capacity[k]-reserved[k] for k in capacity}
        assert headroom['memory_bytes'] >= MEMORY and headroom['disk_bytes'] >= 4 * 1024**2, 'primary quantity headroom'
    finally:
        connection.close()
    env = dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0')
    assert subprocess.check_output(['git', '-C', str(ACTOR), 'rev-parse', 'HEAD'], env=env).decode().strip() == ACTOR_HEAD
    sys.path.insert(0, str(ACTOR))
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    registry = Reservations.open_existing(REGISTRY)
    lease = registry.reserve(out.name, [dict(path=str(SOURCE.parent), access='read'),
        dict(path=str(ACTOR), access='read'), dict(path=str(out), access='write')],
        ttl_seconds=900, demands=dict(slots=1, memory_bytes=MEMORY, disk_bytes=4 * 1024**2))
    try:
        out.mkdir()
        (out/'reservation.json').write_text(json.dumps(lease, indent=2)+'\n')
        owner = dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],
            boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
            cgroup=Path('/proc/self/cgroup').read_text(), executable=str(Path('/proc/self/exe').resolve()))
        (out/'owner.json').write_text(json.dumps(owner, indent=2)+'\n')
        (out/'primary-headroom.json').write_text(json.dumps(dict(capacity=capacity,reserved=reserved,available=headroom,
            OS_memory_available=available,root_free_bytes=disk.f_bavail*disk.f_frsize),indent=2)+'\n')
        resource.setrlimit(resource.RLIMIT_AS, (1024**3, 1024**3))
        resource.setrlimit(resource.RLIMIT_CPU, (300, 300))
        before = SOURCE.stat()
        assert before.st_size == SIZE
        digest = hashlib.sha256()
        with SOURCE.open('rb') as source:
            while block := source.read(1024**2):
                digest.update(block)
        assert digest.hexdigest() == SHA
        with SOURCE.open('rb') as source, mmap.mmap(source.fileno(), 0, access=mmap.ACCESS_READ) as data:
            reader = SelectedSummary(data)
            finish = reader.walk()
            assert reader.whitespace(finish) == SIZE
        after = SOURCE.stat()
        assert (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns) == (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns)
        result = dict(kind='Elder_actual_ClassicRs_selected_summary', schema_version=1,
            UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),
            source=dict(path=str(SOURCE), bytes=SIZE, sha256=SHA),
            root_keys=reader.root_keys, selected_leaves=reader.rows, array_counts=reader.array_counts,
            source_hash_verified_before=True, source_stat_unchanged_after=True,
            full_primary_audit=False, native_execution=False, scientific_verdict=None,
            caveat='Selected JSON fields only. Skipped containers are scanned for boundaries, not semantically audited; all original bytes retained.')
        encoded=(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode()
        assert len(encoded) <= MAX_OUTPUT
        with (out/'selected-summary.json').open('xb') as destination:
            destination.write(encoded)
        print(json.dumps(dict(extraction_complete=True, output=str(out/'selected-summary.json'),
            bytes=len(encoded),sha256=hashlib.sha256(encoded).hexdigest(),native_execution=False)))
    finally:
        registry.release(lease['token'], note='Owned bounded read-only summary extraction finished or failed; original closed candidate and live baseline unchanged')


if __name__ == '__main__':
    main()
