"""Read only old P7 reservation facts; never release or certify nonexecution."""
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import sqlite3
import subprocess
import sys
import time
import traceback

sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
VIEW = C.parent/'nmsdk-axone-sdks/4683d09e-p7read-01'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'p7-storage477-source-01'
OUT = D/'Reviews/p7-storage477-01'
JOB = C/'p7-storage477-job-01'
POOL = C/'bound-p7-capacity434-02'
ROOT = '4683d09e347a2fcbfe3e8cdf60458204e24365ba'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
MIB = 1024**2
FAMILIES = {
    'p7wc-4683d09e-a12404e3f9ce': ('p7-host-control456-control-owner-05',
        'p7-host-control456-control-job-05', 'p7-host-control456-control-05',
        'aac490d912a2c49fe659606087bc657d235262b1a3a88d9aec4845143ccbe904'),
    'p7wc-4683d09e-5983598977eb': ('p7-input-control460-control-owner-02',
        'p7-input-control460-control-job-02', 'p7-input-control460-control-02',
        'd059e4781a022a7beb80bff29c1d056e9125396b3e555f3abdf62922b994c646'),
}


def need(condition, reason):
    if not condition:raise ValueError('P7_storage477_'+reason)


def private(path, exists=True):
    path = Path(path).absolute()
    need(all(not p.is_symlink() and not p.is_junction() for p in (path, *path.parents)), 'private_path')
    need(path.resolve(strict=exists) == path, 'canonical_path')
    return path


def record(path):
    path = private(path);before = path.stat()
    need(path.is_file() and 0 <= before.st_size <= MIB, 'bounded_regular_file')
    raw = path.read_bytes();after = path.stat()
    need((before.st_ino, before.st_size, before.st_mtime_ns) == (after.st_ino, after.st_size, after.st_mtime_ns),
         'changed_during_read')
    return dict(path=str(path), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def read(path):record(path);return json.loads(Path(path).read_bytes())


def save(path, value):
    raw = (json.dumps(value, sort_keys=True, indent=2, allow_nan=False)+'\n').encode()
    need(len(raw) <= MIB and private(Path(path).parent).is_relative_to(OUT), 'own_bounded_output')
    with Path(path).open('xb') as stream:stream.write(raw)


def blob(repo, commit, name):
    value = subprocess.run([str(GIT), '-C', str(repo), 'show', commit+':'+name],
                           capture_output=True, timeout=60, creationflags=0x08000000)
    need(value.returncode == 0 and 0 < len(value.stdout) <= MIB, 'git_bytes')
    return value.stdout


def declaration():
    source, policy = read(OWN/'source.json'), read(OWN/'protocol.json')
    need(source['kind'] == 'axone_P7_reserved_storage_audit477_source' and len(source['files']) == 1,
         'source_schema')
    row = source['files'][0];ref = record(OWN/row['name'])
    need(row['name'] == Path(__file__).name and Path(__file__).read_bytes() == (OWN/row['name']).read_bytes() and
         all(ref[k] == row[k] for k in ('bytes', 'sha256')) and
         Path(__file__).read_bytes() == blob(CACHE, source['root_commit'], row['workspace_path']) and
         (OWN/'protocol.json').read_bytes() == blob(CACHE/'Bin', source['bin_commit'], source['policy_workspace_path']),
         'published_source_and_policy')
    pair = subprocess.run([str(GIT), '-C', str(CACHE), 'rev-parse', source['root_commit']+':Bin'],
                          capture_output=True, timeout=60, creationflags=0x08000000)
    need(pair.returncode == 0 and pair.stdout.decode().strip() == source['bin_commit'], 'source_gitlink')
    need(policy == dict(kind='axone_P7_reserved_storage_audit477_protocol', schema_version=1,
         target_families=sorted(FAMILIES), database_mode='ro', maximum_rows=64,
         models_allowed=False, compiler_allowed=False, database_writes_allowed=False,
         settlement_authorized=False, nonexecution_not_certified=True,
         limits=dict(memory_bytes=2*1024**3, maximum_processes=4, maximum_wall_seconds=1200)), 'readonly_policy')
    return source


def parent(family, values):
    owner_name, job_name, output_name, digest = values
    output = D/'Reviews'/output_name;job = C/job_name
    proof_path, owner_path = output/'verification.json', C/owner_name/'result.json'
    proof, owner = read(proof_path), read(owner_path)
    closed, identity, request = [read(job/name) for name in ('result.json', 'owned-process.json', 'request.json')]
    need(record(proof_path)['sha256'] == digest and owner['verification'] == record(proof_path) and
         owner['finished'] is True and owner['complete'] is False and proof['finished'] is True and
         proof['complete'] is False and proof['plan']['control_family'] == family and
         owner['owned_job'] == closed and closed['execution'] == 'process_error' and
         closed['validity'] == 'valid' and type(closed['returncode']) is int and closed['returncode'] == 1 and
         closed['all_processes_closed'] is True and closed['descendants_terminated'] is False and
         identity['job_name'] == request['job_name'] == closed['job_name'] and
         identity['creation_filetime'] == closed['process_times']['creation_filetime'] and
         int(closed['process_times']['exit_filetime']) > int(identity['creation_filetime']), 'closed_original_parent')
    entry = record(request['entry']['path'])
    need(request['entry'] == dict(path=entry['path'], size=entry['bytes'], sha256=entry['sha256']), 'original_parent_entry')
    refs = {str(path):record(path) for path in (proof_path, owner_path, job/'result.json',
        job/'owned-process.json', job/'request.json', Path(entry['path']))}
    return dict(proof=record(proof_path), owner=record(owner_path), identity=identity,
        request_record=record(job/'request.json'), execution=closed['execution'], returncode=closed['returncode'],
        child_reservation_settlement_authorized=False), refs


def reserved():
    db_path = private(POOL/'capacity.sqlite3')
    db = sqlite3.connect(db_path.as_uri()+'?mode=ro', uri=True, timeout=5)
    try:
        db.row_factory = sqlite3.Row;db.execute('PRAGMA query_only=ON')
        deadline = time.monotonic()+5
        db.set_progress_handler(lambda:int(time.monotonic() > deadline), 1000)
        persisted = json.loads(db.execute('SELECT value FROM metadata WHERE key=?', ('capability',)).fetchone()[0])
        need(persisted == read(POOL/'capability.json'), 'same_persisted_capability')
        rows = [dict(row) for row in db.execute('SELECT * FROM allocations WHERE state=? AND '
            '(attempt_id GLOB ? OR attempt_id GLOB ?) ORDER BY attempt_id LIMIT 65',
            ('reserved', sorted(FAMILIES)[0]+'-*', sorted(FAMILIES)[1]+'-*'))]
        need(0 < len(rows) <= 64, 'finite_scoped_reservations')
        return rows
    finally:db.close()


def candidate(row):
    attempt = row['attempt_id'];family = next((f for f in FAMILIES if attempt.startswith(f+'-')), None)
    need(family is not None and re.fullmatch('[a-z0-9-]{1,96}', attempt) and row['root_commit'] == ROOT and
         row['state'] == 'reserved' and type(row['requested']) is int and row['requested'] > 0, 'old_target_reservation')
    ticket_path = D/'Reservations/MainDisk'/(attempt+'.json')
    need(row['ticket_path'] == str(ticket_path) and json.loads(row['ticket_record']) ==
         {k:v for k,v in record(ticket_path).items() if k != 'path'}, 'unchanged_reservation_ticket')
    ticket = read(ticket_path)
    need(ticket['attempt_id'] == attempt and ticket['token'] == row['token'] and
         ticket['case_id'] == row['case_id'] and ticket['root_commit'] == ROOT and
         ticket['owner_nonce'] == row['owner_nonce'] and ticket['reserved_bytes'] == row['requested'] and
         ticket['registry_directory'] == str(POOL) and ticket.get('purpose', 'native') in ('native', 'analysis'),
         'bound_ticket_row')
    purpose = ticket.get('purpose', 'native');folder = D/('NativeChecks' if purpose == 'native' else 'Experiments')/attempt
    private(folder, exists=False)
    result_path = folder/'result.json';seal_path = D/'Seals'/attempt/'pointer.archive.json'
    refs = {str(ticket_path):record(ticket_path)}
    facts = {}
    for label, path in (('result', result_path), ('pointer', seal_path)):
        private(path, exists=False);facts[label+'_exists'] = path.is_file()
        if path.is_file():refs[str(path)] = record(path)
    return dict(attempt_id=attempt, family=family, case_id=row['case_id'], purpose=purpose,
        requested_bytes=row['requested'], ticket=record(ticket_path),
        conventional_attempt_directory=str(folder), conventional_attempt_directory_exists=folder.is_dir(),
        collective_runtime_ticket=attempt == family+'-runtimes-01', **facts,
        absence_is_not_proof_of_nonexecution=True, settlement_authorized=False), refs


def worker():
    state = dict(complete=False, finished=False, models_executed=False, compiler_executed=False,
        sqlite_writes_performed=False, settlement_authorized=False, scientific_P7_admitted=False,
        nonexecution_certified=False)
    try:
        need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_only')
        os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
        source = declaration();capability = record(POOL/'capability.json')
        need(capability['sha256'] == '661fb5a1eb72b4d1ae464410503e3c8376414bb58e88eed233a3185379dbbc14', 'frozen_capability')
        parents, refs = {}, {str(POOL/'capability.json'):capability}
        for family, values in FAMILIES.items():parents[family], more = parent(family, values);refs.update(more)
        before = reserved();rows = []
        for item in before:value, more = candidate(item);rows.append(value);refs.update(more)
        for path, ref in refs.items():need(record(path) == ref, 'old_evidence_changed')
        need(reserved() == before and declaration() == source, 'target_rows_or_source_changed')
        save(OUT/'reservation-facts.json', dict(kind='axone_P7_old_reserved_storage_facts', schema_version=1,
            parents=parents, rows=rows, evidence=refs, settlement_authorized=False, nonexecution_certified=False))
        state.update(complete=True, producer_root=source['root_commit'], producer_bin=source['bin_commit'],
            target_families=sorted(FAMILIES), scoped_reserved_rows=len(rows), scoped_reserved_bytes=sum(r['requested_bytes'] for r in rows),
            native_rows=sum(r['purpose'] == 'native' for r in rows),
            analysis_rows=sum(r['purpose'] == 'analysis' for r in rows),
            existing_conventional_directories=sum(r['conventional_attempt_directory_exists'] for r in rows),
            existing_results=sum(r['result_exists'] for r in rows), existing_pointers=sum(r['pointer_exists'] for r in rows),
            detailed_facts=record(OUT/'reservation-facts.json'), database_opened_only_mode_ro=True,
            other_current_scientific_reservations_not_audited=True)
    except Exception:state['error'] = traceback.format_exc()
    state['finished'] = True;save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:return worker()
    need(not sys.argv[1:], 'explicit_readonly_audit');OUT.mkdir(exist_ok=False)
    sys.path.insert(0, str(VIEW))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'], output=JOB,
            memory_bytes=2*1024**3, maximum_processes=4, maximum_wall_seconds=1200) as job:
        result = job.wait()
    save(OUT/'owner.json', result)
    return 0 if result['execution'] == 'completed' and result['returncode'] == 0 and result['all_processes_closed'] and not result['descendants_terminated'] else 1


if __name__ == '__main__':raise SystemExit(main())
