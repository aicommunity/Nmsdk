"""Load exactly the frozen25-module managed interleaved reader closure.

The caller binds records to its Git-qualified inventory and closed context
proof. SDK/package provenance remains independently required. All25 source
bytes and the entire namespace are checked before any canonical replacement.
"""
import importlib.util
from pathlib import Path
import sys
from p8_peer_closed_transport import record
import p8_cohort_independent_reading as baseline

EXTRA=('p8_interleaved_schedule_reading','p8_interleaved_peer_reading','p8_interleaved_managed_journal',
    'p8_interleaved_receipt_reading','p8_interleaved_training_reading','p8_interleaved_parent_reading')


def need(value,reason):
    if not value:raise ValueError('p8_interleaved_context_'+reason)


def load_reader_context(directory,records):
    declared=Path(directory)
    need(not declared.is_symlink() and not declared.is_junction(),'no_redirected_context_directory')
    directory=declared.resolve(strict=True);sys.dont_write_bytecode=True
    need(type(records) is dict and len(records)==25 and {n+'.py' for n in EXTRA}<=set(records),'exact_25_module_inventory')
    need(directory.is_dir() and not directory.is_symlink() and not directory.is_junction(),'private_real_module_directory')
    need({p.name for p in directory.iterdir()}==set(records),'exact_entire_module_namespace')
    for name,value in records.items():
        need(Path(name).name==name and name.endswith('.py') and record(directory/name)==value,'every_source_before_canonical_import')
    base={k:v for k,v in records.items() if k not in {n+'.py' for n in EXTRA}}
    parent=baseline.load_reader_context(directory,base)
    loaded={}
    for name in EXTRA:
        spec=importlib.util.spec_from_file_location(name,directory/(name+'.py'))
        module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module);loaded[name]=module
    physical=loaded['p8_interleaved_training_reading']
    need(physical.PhysicalTrainStream is parent.PhysicalTrainStream and
        physical.InterleavedManagedPhysicalStream.__bases__==(parent.PhysicalTrainStream,),
        'one_actual_qualified_physical_reader_class')
    complete=loaded['p8_interleaved_parent_reading']
    need(complete.read_calibrated_export is parent.read_calibrated_export and
        complete.read_interleaved_primary is physical.read_interleaved_primary,
        'full_reader_uses_the_same_qualified_physical_and_Cal_code')
    for name,module in loaded.items():
        need(Path(module.__file__).resolve(strict=True)==directory/(name+'.py'),'no_SDK_or_old_context_fallback')
    return complete
