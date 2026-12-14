"""Science-only input128; original byte limits/format/checks stay unchanged."""
import ast
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from types import ModuleType

BASE_BLOB = '1c0ab10134a48bdf84a9b4fbd80edb05e371ba19'
BASE_MODULE = 'Scripts.StructTrain.AxoneTimeLearner.native_input_bundle'
PROFILE = dict(kind='axone_P7_scientific_input_bundle_capacity', schema_version=1,
    profile_id='P7-scientific-inputs128-bytes32MiB-v1', base_blob_oid=BASE_BLOB,
    maximum_members=128, maximum_source_bytes=32*1024**2, maximum_bundle_bytes=64*1024**2,
    native_gate_maximum_roles=8, package_schema_version=1, all_original_declarations_required=True,
    native_execution_attested=False, scientific_execution_authorized=False)


def need(condition, reason):
    if not condition:raise ValueError('P7_scientific_capacity_'+reason)


def transformed(raw):
    need(type(raw) is bytes and 0 < len(raw) <= 1024**2, 'base_size')
    raw = raw.replace(b'\r\n', b'\n')
    need(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest() == BASE_BLOB, 'base_source_changed')
    tree = ast.parse(raw)
    found = [n for n in tree.body if isinstance(n, ast.Assign) and [ast.unparse(t) for t in n.targets] == ['MAXIMUM_MEMBERS']]
    need(len(found) == 1 and isinstance(found[0].value, ast.Constant) and
         type(found[0].value.value) is int and found[0].value.value == 32, 'one_original_capacity')
    found[0].value = ast.Constant(128)
    return ast.fix_missing_locations(tree)


def module(raw):
    result = ModuleType(BASE_MODULE+'_scientific_capacity128')
    result.__file__ = str(Path(__file__).resolve(strict=True))
    result.__package__ = BASE_MODULE.rsplit('.', 1)[0]
    exec(compile(transformed(raw), result.__file__, 'exec'), result.__dict__)
    need(result.MAXIMUM_MEMBERS == 128 and result.MAXIMUM_SOURCE_BYTES == 32*1024**2 and
         result.MAXIMUM_BUNDLE_BYTES == 64*1024**2, 'unchanged_byte_budgets')
    result.capacity_profile = deepcopy(PROFILE)
    return result


def declaration_scope(rows):
    need(type(rows) is list, 'declarations_type')
    raw = (json.dumps(rows, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)+'\n').encode()
    need(len(raw) <= 1024**2, 'declarations_bound')
    return dict(members=len(rows), total_source_bytes=sum(r['bytes'] for r in rows),
                ordered_declarations_sha256=hashlib.sha256(raw).hexdigest(),
                native_execution_attested=False, scientific_execution_authorized=False)
