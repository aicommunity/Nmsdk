"""Own and archive one independent P7 control audit; never replay Native."""
import argparse
import json
import os
from pathlib import Path
import socket
import sys
import time
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import robustness_window_control as c
import robustness_control_aggregate as reader
from main_capacity import DiskCapacity, record
from windows_owned_worker import OwnedWorker
from run_robustness_engineering_pipeline import seal_attempt, verify_closed
from run_all_span_local_evaluation_pipeline import tree_bytes
from run_robustness_control_controller import names

META = 128*1024**2


def output_name(execution, number):
    c.need(type(number) is int and 1 <= number <= 99 and execution.endswith('-execution-01'), 'aggregate_analysis_number')
    return execution[:-len('-execution-01')]+f'-aggregate-{number:02d}'


def run(a):
    source = a.source_root.resolve(strict=True)
    c.need(source.is_relative_to(Path(r'C:\Projects\nmsdk-axone-sdks')) and
        (source/c.b.h.SCRIPTS/'run_robustness_control_aggregate.py').read_bytes() == Path(__file__).read_bytes(), 'aggregate_published_runner')
    seal = c.b.h.load('P7_aggregate_owner_sealer', source/c.b.h.SCRIPTS/'Seal-Server15Attempt.py')
    data, marker, _ = seal.root_identity(a.data_root, c.b.h.ARCHIVE)
    pointer = c.b.h.verified_pointer(data, a.execution_pointer, seal, False)
    execution = c.b.h.member(data, pointer['attempt_relative']);report = c.b.h.read(execution/'result.json')
    c.need(report.get('kind') == 'axone_robustness_control_execution' and report.get('analysis_complete') is True, 'aggregate_positive_execution_required')
    plan = c.b.h.read(source/c.PLAN)
    condition = c.b.h.read(c.b.h.member(source, plan['condition_record']['workspace_path']))
    ids = names(report['root_commit'], condition['id'])
    c.need(execution == data/'Experiments'/ids['execution'], 'aggregate_exact_execution')
    pool = DiskCapacity(condition['capacity_policy']['registry_directory'])
    c.need(record(pool.directory/'capability.json') == condition['capacity_policy']['capability_record'] and
        pool.capability['storage_id'] == c.b.h.ARCHIVE and pool.capability['volume_serial'] == marker['volume_serial'] and
        Path(pool.capability['disk_root']).resolve(strict=True) == data, 'aggregate_quantity_binding')
    output = data/'Experiments'/output_name(ids['execution'], a.analysis_number)
    c.need(not output.exists() and not (data/'Seals'/output.name).exists(), 'aggregate_fresh_analysis_only')
    import shutil
    c.need(shutil.disk_usage(data).free >= 64*1024**3+META, 'aggregate_free_disk')
    ticket_path = pool.reserve(output.name, condition['id']+'_control_aggregate', report['root_commit'], META,
                               str(uuid.uuid4()), purpose='analysis')
    output.mkdir()
    entry = source/c.b.h.SCRIPTS/'Analyze-Server15RobustnessControlAggregate.py'
    argv = ['--data-root', str(data), '--execution-pointer', str(a.execution_pointer.resolve(strict=True)),
        '--archive-adapter', str(source/c.b.h.SCRIPTS/'Seal-Server15Attempt.py'),
        '--archive-adapter-sha256', record(source/c.b.h.SCRIPTS/'Seal-Server15Attempt.py')['sha256'],
        '--output', str(output/'analysis')]
    with OwnedWorker(python=sys.executable, entry=entry, arguments=argv, output=output/'owned-reader',
            memory_bytes=2*1024**3, maximum_processes=8, maximum_wall_seconds=3600) as job:
        while True:
            reason = None
            if tree_bytes([output]) >= META-4*1024**2:reason = 'aggregate_metadata_stop_threshold'
            if shutil.disk_usage(data).free < 64*1024**3:reason = 'aggregate_minimum_free_disk'
            closed = job.cancel() if reason else job.poll()
            if closed is not None:break
            time.sleep(1.)
    verify_closed(closed)
    component_path = output/'analysis/result.json'
    component = c.b.h.read(component_path) if component_path.exists() else {}
    complete = component.get('analysis_complete') is True and closed['returncode'] == 0 and reason is None
    result = dict(component, kind=reader.KIND, schema_version=1, analysis_complete=complete,
        group_execution_accepted_for_P7_control=complete,
        independent_group_audit_complete=complete, scientific_group_execution_accepted=False,
        models_executed=False, owned_reader_result=closed, stop_reason=reason,
        component_result_record=record(component_path) if component_path.exists() else None,
        execution_pointer_record={'path':str(a.execution_pointer), **record(a.execution_pointer)})
    (output/'result.json').write_bytes(c.b.encode(result))
    pointer_path, archived = seal_attempt(seal, data, output, 'analysis')
    ticket = c.b.h.read(ticket_path)
    settlement = pool.commit_analysis_closed(ticket['token'], archived, closed)
    c.quantity_commit_valid(settlement)
    return {'analysis_pointer': str(pointer_path), 'analysis_complete': complete, 'quantity_commit': settlement,
            'native_replayed': False, 'scientific_group_execution_accepted': False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('source-root','data-root','execution-pointer'):p.add_argument('--'+key, type=Path, required=True)
    p.add_argument('--analysis-number', type=int, default=1)
    a = p.parse_args();sys.dont_write_bytecode = True
    c.need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'aggregate_owner_server15_only')
    os.environ['PATH'] = str(Path(c.runtime.GIT).parent)+os.pathsep+os.environ.get('PATH','')
    os.environ['GIT_OPTIONAL_LOCKS'] = '0'
    result = run(a);print(json.dumps(result));return 0 if result['analysis_complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
