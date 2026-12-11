"""Idle-only Main admission changes; never resize a live writer or disk pool."""
from pathlib import Path
import shutil

GIB = 1024**3


def capacity_policy(host):
    old = {
        'Elder': (1, 24, 80), 'M40': (2, 32, 96),
        'Jump12': (1, 24, 96), 'Worker4': (1, 16, 24),
    }[host]
    new = (2, 40, 160) if host == 'M40' else (2, old[1], old[2])
    quantities = lambda v: dict(slots=v[0], memory_bytes=v[1]*GIB, disk_bytes=v[2]*GIB)
    return quantities(old), quantities(new)


def idle_blocker(view, expected, target):
    if view['capacity'] == target:
        return 'already_configured'
    if view['capacity'] != expected:
        return 'unrecognized_policy_preserved'
    if any(r['state'] == 'held' for r in view['leases']):
        return 'held_leases_preserved'
    # Released leases can still belong to a long-lived cached old writer.
    if any(r['owner_status'] == 'identity_live' for r in view['leases']):
        return 'live_previous_writer_preserved'
    return None


def parallel_capacity_transition(host, base, host_root):
    """Called on the original Linux host before admission, not by a live worker.

    Main identity/history and all disk-pool policies remain unchanged. The
    transaction rechecks held leases atomically; a racing reservation wins
    safely. Capacity is a ceiling, not a reservation: every later phase still
    checks actual free memory, disk floors and its full resource demand.
    """
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations, ReservationError
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    from Scripts.StructTrain.TimeLearner.native_evidence import require
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    expected, target = capacity_policy(host)
    database = Path(host_root)/'resource-reservations.sqlite3'
    view = Reservations.read_snapshot(database)
    blocked = idle_blocker(view, expected, target)
    if blocked:
        return dict(state=blocked, capacity=view['capacity'])
    # Do not alter admission while an unregistered/foreign Native is running.
    natives = []
    for proc in Path('/proc').glob('[0-9]*'):
        try:
            name = (proc/'exe').resolve(strict=True).name.lower()
            if name.startswith(('neuromodelercon', 'test_pulselib_')):
                natives.append(int(proc.name))
        except (OSError, RuntimeError):
            pass
    if natives:
        return dict(state='native_processes_preserved', native_pids=natives)
    closures = []
    for contained in sorted(Path(base).glob('readbacks/*/source/cases/*/process/contained')):
        if not (contained/'request.json').is_file():
            continue
        result = inspect(contained)
        if not result['all_processes_closed']:
            return dict(state='recorded_native_group_preserved', path=str(contained))
        closures.append(dict(path=str(contained), observation=result))
    total = int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines()
                     if l.startswith('MemTotal:')))*1024
    floor = {'Elder':16, 'M40':64, 'Jump12':32, 'Worker4':16}[host]*GIB
    if total < target['memory_bytes']+GIB or shutil.disk_usage(base).free < target['disk_bytes']+floor:
        return dict(state='physical_capacity_insufficient', proposed=target)
    ledger = Reservations.open_existing(database)
    try:
        record = ledger.resize_idle_capacity(expected, target,
            reason='DendrTimeLearner-2 user parallelism review 2026-12-11; idle Main only; unchanged scientific limits and disk pools')
    except ReservationError as error:
        # Another legitimate writer may reserve between observation and resize.
        if str(error) in ('reservation_capacity_resize_requires_idle',
                          'reservation_ledger_schema_or_worker_changed',
                          'reservation_capacity_resize_expected_mismatch'):
            return dict(state='concurrent_policy_or_reservation_preserved', reason=str(error))
        raise
    after = Reservations.read_snapshot(database)
    require(after['capacity'] == target and after['database_identity'] == view['database_identity'],
            'parallel_capacity_readback_identity_changed')
    proof = dict(kind='dendr_timelearner2_idle_parallel_capacity_transition', schema_version=1,
                 host=host, change=record, database_identity=after['database_identity'],
                 recorded_group_closures=closures, held_leases_before=0,
                 live_previous_writers_before=0, native_pids_before=natives,
                 readback_capacity=after['capacity'], disk_pools_changed=False,
                 scientific_limits_changed=False, native_model_calls=0)
    output = Path(base)/'parallel-capacity-20261211-a1'
    output.mkdir(exist_ok=True)
    write_json_record(output/'transition.json', proof, output_root=output)
    return dict(state='idle_capacity_changed', proof=proof)
