"""Bind a native qualification case to its live owned outer worker Job.

This version admits only the M4 observer engineering control. Scientific
P4/P6 conditions remain disabled until independent physical-trace parity.
"""
from __future__ import annotations
import ctypes as C
import os
from pathlib import Path
import re

from .windows_group_reservation import GroupReservation, load, need, private, record, write

SCOPE = 'native_qualification_only'
KIND = 'axone_native_group_slot_ticket'


def inventory(directory):
    directory = private(directory).resolve(strict=True); values = {}
    for path in sorted(directory.rglob('*')):
        private(path)
        if path.is_file():
            row = record(path); values[path.relative_to(directory).as_posix()] = {k:v for k,v in row.items() if k != 'path'}
    need({'Test_PulseLib_StorageComponents.exe','NeuroModelerConsole.ini'}.issubset(values),
         'native_group_runtime_incomplete')
    return values


def _qualification_recipe(recipe, selected_test_id):
    need(recipe.get('kind') == 'axone_local_m4_observer_control_contract' and
         recipe.get('protocol_id') == 'P5-local-m4-observer-control-v3' and
         recipe.get('expected_test_ids') == [selected_test_id], 'native_group_qualification_control_only')


def specifications_valid(specifications, manifest, *, _recipe_validator=_qualification_recipe):
    need(type(specifications) is dict and set(specifications) == {w['case_id'] for w in manifest['workers']},
         'native_group_exact_slot_inventory')
    roots = set(); runtimes = []; outputs = []
    for worker in manifest['workers']:
        item = specifications[worker['case_id']]
        need(set(item) == {'source_root','source_root_commit','data_root','archive_id','runtime','protocol',
                          'test_id','output','memory_bytes','wall_seconds'}, 'native_group_slot_specification')
        need(re.fullmatch('[0-9a-f]{40}',item['source_root_commit']) and
             type(item['memory_bytes']) is int and 32*1024**2 <= item['memory_bytes'] <= worker['memory_bytes']-64*1024**2 and
             type(item['wall_seconds']) is int and 1 <= item['wall_seconds'] <= min(86400,worker['maximum_wall_seconds']-30),
             'native_group_inner_limits')
        source = private(item['source_root']).resolve(strict=True); data = private(item['data_root']).resolve(strict=True)
        runtime = private(item['runtime']).resolve(strict=True); output = private(item['output'])
        need(runtime.is_relative_to(data/'Runtime') and output.is_relative_to(data/'NativeChecks') and
             not source.is_relative_to(runtime) and not runtime.is_relative_to(source) and
             not output.is_relative_to(runtime) and not runtime.is_relative_to(output), 'native_group_private_paths')
        need(not any(runtime == p or runtime.is_relative_to(p) or p.is_relative_to(runtime) for p in runtimes) and
             not any(output == p or output.is_relative_to(p) or p.is_relative_to(output) for p in outputs),
             'native_group_overlapping_slots')
        runtimes.append(runtime); outputs.append(output); roots.add((str(source),item['source_root_commit']))
        protocol = private(item['protocol']).resolve(strict=True)
        need(protocol.is_relative_to(source), 'native_group_protocol_outside_source')
        recipe = load(protocol)
        _recipe_validator(recipe,item['test_id'])
        need(item['archive_id'] == '7d37d9df-beda-4bdd-9cc2-7068e364f154', 'native_group_archive_identity')
    need(len(roots) == 1, 'native_group_mixed_source_roots')


def prepare_tickets(reservation, manifest, specifications):
    return _prepare_tickets(reservation,manifest,specifications,scope=SCOPE,schema_version=1,
                            recipe_validator=_qualification_recipe)


def _prepare_tickets(reservation, manifest, specifications, *, scope, schema_version,
                     recipe_validator, extra=None):
    specifications_valid(specifications,manifest,_recipe_validator=recipe_validator)
    directory = reservation.directory/'groups'/manifest['group_id']; paths = {}
    for ordinal, worker in enumerate(manifest['workers']):
        spec = specifications[worker['case_id']]
        runtime_inventory = directory/('runtime-'+str(ordinal)+'.json')
        write(runtime_inventory,inventory(spec['runtime']))
        path = directory/('native-'+str(ordinal)+'.json')
        ticket = {'kind':KIND,'schema_version':schema_version,'execution_scope':scope,'group_id':manifest['group_id'],
            'registry_directory':str(reservation.directory),'case_id':worker['case_id'],
            'source_root':str(Path(spec['source_root']).resolve(strict=True)),
            'source_root_commit':spec['source_root_commit'],'data_root':str(Path(spec['data_root']).resolve(strict=True)),
            'archive_id':spec['archive_id'],'runtime_directory':str(Path(spec['runtime']).resolve(strict=True)),
            'runtime_inventory':record(runtime_inventory),'protocol':record(Path(spec['protocol']).resolve(strict=True)),
            'selected_test_id':spec['test_id'],'output_directory':str(Path(spec['output']).resolve()),
            'memory_bytes':spec['memory_bytes'],'wall_seconds':spec['wall_seconds'],
            'slot_lock':str(directory/('native-'+str(ordinal)+'.lock'))}
        if extra is not None:ticket.update(extra[worker['case_id']])
        write(path,ticket); reservation.attach_before_start(manifest['group_id'],worker['case_id'],path)
        paths[worker['case_id']] = path
    return paths


def _lock_is_held(path):
    import msvcrt
    stream = Path(path).open('r+b'); acquired = False
    try:
        stream.seek(0)
        try: msvcrt.locking(stream.fileno(),msvcrt.LK_NBLCK,1); acquired = True
        except OSError: return True
        return False
    finally:
        if acquired: stream.seek(0); msvcrt.locking(stream.fileno(),msvcrt.LK_UNLCK,1)
        stream.close()


def admit(path, *, source_root, source_root_commit, data_root, archive_id, runtime, protocol,
          selected_test_id, output, memory_bytes, wall_seconds):
    return _admit(path,source_root=source_root,source_root_commit=source_root_commit,data_root=data_root,
        archive_id=archive_id,runtime=runtime,protocol=protocol,selected_test_id=selected_test_id,
        output=output,memory_bytes=memory_bytes,wall_seconds=wall_seconds,scope=SCOPE,schema_version=1,
        binding_validator=lambda ticket,recipe:_qualification_recipe(recipe,selected_test_id))


def _admit(path, *, source_root, source_root_commit, data_root, archive_id, runtime, protocol,
           selected_test_id, output, memory_bytes, wall_seconds, scope, schema_version, binding_validator):
    path = private(path).resolve(strict=True); ticket = load(path)
    fields = {'kind','schema_version','execution_scope','group_id','registry_directory','case_id','source_root',
        'source_root_commit','data_root','archive_id','runtime_directory','runtime_inventory','protocol',
        'selected_test_id','output_directory','memory_bytes','wall_seconds','slot_lock'}
    if schema_version==2:fields.add('scientific_binding')
    need(set(ticket) == fields and ticket['kind'] == KIND and type(ticket['schema_version']) is int and
         ticket['schema_version'] == schema_version and ticket['execution_scope'] == scope, 'native_group_ticket_schema_or_scope')
    registry = GroupReservation(ticket['registry_directory'])
    manifest,_ = registry._manifest(ticket['group_id']); directory = registry.directory/'groups'/manifest['group_id']
    need(path.parent == directory, 'native_group_ticket_outside_group')
    slots = [w for w in manifest['workers'] if w['case_id'] == ticket['case_id']]
    need(len(slots) == 1, 'native_group_ticket_slot_missing'); worker = slots[0]
    ordinal = [w['case_id'] for w in manifest['workers']].index(worker['case_id'])
    registration_path = directory/('registration-'+str(ordinal)+'.json'); registration = load(registration_path)
    need(registration['kind'] == 'axone_windows_group_slot_registration' and registration['schema_version'] == 1 and
         registration['group_id'] == manifest['group_id'] and registration['case_id'] == ticket['case_id'] and
         registration['manifest'] == record(directory/'manifest.json') and registration['attachment'] == record(path) and
         registration['binding']['job_name'] == worker['job_name'], 'native_group_ticket_registration_changed')
    expected = dict(source_root=str(Path(source_root).resolve(strict=True)),source_root_commit=source_root_commit,
        data_root=str(Path(data_root).resolve(strict=True)),archive_id=archive_id,
        runtime_directory=str(Path(runtime).resolve(strict=True)),selected_test_id=selected_test_id,
        output_directory=str(Path(output).resolve()),memory_bytes=memory_bytes,wall_seconds=wall_seconds)
    need(all(ticket[k] == v for k,v in expected.items()) and ticket['protocol'] == record(Path(protocol).resolve(strict=True)),
         'native_group_requested_case_disagrees')
    need(ticket['slot_lock'] == str(directory/('native-'+str(ordinal)+'.lock')) and
         type(memory_bytes) is int and memory_bytes <= worker['memory_bytes']-64*1024**2 and
         type(wall_seconds) is int and wall_seconds <= worker['maximum_wall_seconds']-30, 'native_group_slot_limits_or_lock_changed')
    recipe = load(protocol)
    frozen_inventory = Path(ticket['runtime_inventory']['path'])
    need(frozen_inventory.parent == directory and record(frozen_inventory) == ticket['runtime_inventory'] and
         load(frozen_inventory) == inventory(runtime), 'native_group_runtime_changed')
    need(registry.identity(manifest['owner']['pid']) == manifest['owner'], 'native_group_owner_identity_changed')
    binding = registration['binding']
    need({'job_name':worker['job_name'],**registry.identity(binding['pid'])} == binding, 'native_group_worker_identity_changed')
    kernel = C.WinDLL('kernel32',use_last_error=True); current = kernel.GetCurrentProcess
    current.restype = registry.api.W.HANDLE; current.argtypes = []
    handle = registry.open_job(0x4,False,worker['job_name']); registry.api.check(handle)
    try:
        belongs = registry.api.W.BOOL()
        registry.api.check(registry.api.in_job(current(),handle,C.byref(belongs)))
        need(bool(belongs.value), 'native_group_caller_not_in_declared_job')
    finally: registry.api.close(handle)
    need(_lock_is_held(registry.lock_file), 'native_group_coordinator_lock_not_held')
    binding_validator(ticket,recipe)
    inputs = [('group_ticket',path),('group_manifest',directory/'manifest.json'),
              ('group_slot_registration',registration_path),('group_capability',registry.directory/'capability.json'),
              ('group_runtime_inventory',frozen_inventory)]
    return {'kind':'axone_native_group_slot_admission','schema_version':schema_version,'execution_scope':scope,
        'group_id':manifest['group_id'],'case_id':worker['case_id'],'slot_lock':ticket['slot_lock'],
        'owner':manifest['owner'],'worker_binding':binding,'caller_pid':os.getpid(),
        'caller_kernel_job_membership_verified':True,'coordinator_lock_observed_held':True,
        'scientific_execution_authorized':False,
        'external_data_inputs':[{'name':name,**record(p)} for name,p in inputs]}
