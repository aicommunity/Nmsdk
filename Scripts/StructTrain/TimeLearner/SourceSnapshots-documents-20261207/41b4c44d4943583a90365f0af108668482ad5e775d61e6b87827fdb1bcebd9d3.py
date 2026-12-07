"""Bind a closed parallel study's separate output to its immutable request.

This permits one exact declared calculation directory, never an arbitrary
external root. File inventories and every child cgroup remain the collector's
responsibility. A stored terminal document alone cannot prove parent closure.
"""
from pathlib import Path
import re
import subprocess

from .collector_provenance import _canonical, _frozen, _json
from .native_evidence import require
from .parallel_output_budget import ParallelOutputBudget
from .runtime import file_record


def _document(record, path):
    require(type(record) is dict and set(record) == {'path', 'size', 'sha256'} and
            Path(record['path']) == path, 'split_collection_exact_file_role')
    _canonical(path)
    require(file_record(path) == record, 'split_collection_file_changed')
    raw, _ = _frozen(path, 2*1024**2)
    value = _json(raw)
    require(file_record(path) == record, 'split_collection_file_changed')
    return value


def validate(base, witness):
    require(type(witness) is dict and set(witness) == {'kind', 'request',
            'terminal', 'owner', 'unit', 'invocation_id'} and
            witness['kind'] == 'closed_parallel_orders_split_output_v1' and
            type(witness['unit']) is str and
            type(witness['invocation_id']) is str and
            re.fullmatch('[0-9a-f]{32}', witness['invocation_id']),
            'split_collection_witness_schema')
    base = _canonical(Path(base))
    request_path = Path(witness['request']['path'])
    require(request_path.name == 'request.json' and
            request_path.parent.parent == base/'requests',
            'split_collection_request_scope')
    request = _document(witness['request'], request_path)
    require(request['kind'] == 'timelearner_linux_parallel_frozen_orders' and
            type(request['schema_version']) is int and request['schema_version'] in (4, 5) and
            Path(request['base']) == base and request['job_id'] == request_path.parent.name and
            request['unit'] == witness['unit'] == 'timelearner-'+request['job_id'],
            'split_collection_original_request')
    outputs = ParallelOutputBudget(request, base)
    metadata, output = outputs.meta, outputs.output
    require(metadata != output and output.is_dir() and metadata.is_dir(),
            'split_collection_separate_output_required')
    _canonical(metadata);_canonical(output)
    terminal = _document(witness['terminal'], metadata/'terminal.json')
    owner = _document(witness['owner'], metadata/'owner.json')
    require(terminal['execution'] == 'completed' and terminal['validity'] == 'valid' and
            terminal['completed_cases'] == 16 and terminal['observations'] == 128 and
            terminal['calculation_output'] == str(output), 'split_collection_terminal_scope')
    require(type(owner['pid']) is int and owner['pid'] > 0 and
            str(owner['start_ticks']).isdigit() and type(owner['boot_id']) is str and
            owner['unit'] == witness['unit'], 'split_collection_owner_identity')
    return metadata, output


def verify_closed(base, witness):
    metadata, output = validate(base, witness)
    owner = _document(witness['owner'], metadata/'owner.json')
    same_boot = owner['boot_id'] == Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    live = False
    if same_boot:
        try:
            fields = Path('/proc', str(owner['pid']), 'stat').read_text().rsplit(') ', 1)[1].split()
            live = fields[19] == str(owner['start_ticks']) and fields[0] not in ('Z', 'X')
        except (FileNotFoundError, ProcessLookupError):
            pass
    require(not live, 'split_collection_parent_still_live')
    state = dict(line.split('=', 1) for line in subprocess.check_output(
        ['systemctl', '--user', 'show', witness['unit'],
         '-p', 'InvocationID', '-p', 'MainPID', '-p', 'ActiveState', '-p', 'SubState'],
        text=True, timeout=15).splitlines())
    require(state['InvocationID'] in ('', witness['invocation_id']) and
            state['MainPID'] == '0' and (state['ActiveState'] in ('inactive', 'failed') or
            state['ActiveState'] == 'active' and state['SubState'] == 'exited'),
            'split_collection_parent_unit_not_closed')
    return dict(metadata=str(metadata), output=str(output), parent_identity_live=False,
                original_owner=witness['owner'], state=state)
