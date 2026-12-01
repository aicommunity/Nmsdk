"""Finite per-case quotas for the four M4 process-parity controls."""
from pathlib import Path
from .main_capacity import DiskCapacity,record
from .main_execution_budget import validate_limits,GIB
from ..TimeLearner.native_gate_inputs import valid_windows_declarations


def need(value,reason):
    if not value: raise ValueError(reason)


def admit_control(recipe,args,data,marker):
    need(recipe['kind']=='axone_local_m4_observer_control_contract' and
         recipe['protocol_id']=='P5-local-m4-observer-control-v3','group_control_recipe')
    limits=recipe['execution_limits']; validate_limits(limits)
    need(args.wall_seconds==limits['maximum_wall_seconds'] and args.memory_bytes==limits['maximum_memory_bytes'],
         'group_control_process_limits')
    need(recipe['capacity_case_id']=='native_group_m4_control' and recipe['archive_id']==args.archive_id and
         Path(recipe['data_root']).resolve(strict=True)==data,'group_control_scope')
    path=getattr(args,'study_capacity_reservation',None)
    need(path is not None,'group_control_quantity_reservation_required'); path=path.resolve(strict=True)
    need(path.is_relative_to(data/'Reservations'/'MainDisk') and not path.is_symlink() and not path.is_junction(),
         'group_control_quantity_ticket_path')
    policy=recipe['capacity_policy']; directory=Path(policy['registry_directory']).resolve(strict=True)
    need(directory.is_relative_to(Path(r'C:\Projects\nmsdk-axone-control')) and
         record(directory/'capability.json')==policy['capability_record'],'group_control_capacity_policy')
    pool=DiskCapacity(directory)
    need(pool.capability['storage_id']==args.archive_id and pool.capability['volume_serial']==marker['volume_serial'] and
         Path(pool.capability['disk_root']).resolve(strict=True)==data,'group_control_capacity_volume')
    capacity=pool.admit(path,case_id=recipe['capacity_case_id'],root_commit=args.expected_root_commit,
        storage_id=args.archive_id,minimum_bytes=limits['maximum_primary_bytes']+GIB)
    inputs=list(recipe['external_data_inputs'])+[{'name':'group_control_capacity_ticket','path':str(path),**record(path)}]
    need(valid_windows_declarations(inputs) and {r['name'] for r in inputs}==
         {'archive_marker','group_control_capacity_policy','group_control_capacity_ticket'},'group_control_external_inputs')
    return {'limits':limits,'capacity_admission':capacity,'external_data_inputs':inputs}
