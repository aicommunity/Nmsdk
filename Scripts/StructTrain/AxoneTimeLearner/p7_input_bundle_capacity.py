"""Explicit capacity adapter for immutable P7 input declarations.

Only the member count changes, from32 to64. Per-file validation, all byte
budgets, source rechecks and the package format remain the original code.
This module grants neither native execution nor a scientific admission.
"""
import ast
import copy
import hashlib
import json
from pathlib import Path
from types import ModuleType

BASE_BLOB = '1c0ab10134a48bdf84a9b4fbd80edb05e371ba19'
BASE_MODULE = 'Scripts.StructTrain.AxoneTimeLearner.native_input_bundle'
PROFILE = {
    'kind': 'axone_P7_exact_input_bundle_capacity', 'schema_version': 1,
    'profile_id': 'P7-exact-inputs64-bytes32MiB-v1',
    'base_blob_oid': BASE_BLOB, 'maximum_members': 64,
    'maximum_source_bytes': 32*1024**2, 'maximum_bundle_bytes': 64*1024**2,
    'native_gate_maximum_roles': 8, 'package_schema_version': 1,
    'all_original_declarations_required': True,
    'native_execution_attested': False, 'scientific_execution_authorized': False,
}


def need(condition, reason):
    if not condition:raise ValueError('P7_input_capacity_'+reason)


def transformed(raw):
    need(type(raw) is bytes and 0<len(raw)<=1024**2, 'base_size')
    raw=raw.replace(b'\r\n',b'\n')
    oid=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    need(oid==BASE_BLOB, 'base_source_changed')
    tree=ast.parse(raw)
    assignments=[node for node in tree.body if isinstance(node,ast.Assign) and
                 [ast.unparse(target) for target in node.targets]==['MAXIMUM_MEMBERS']]
    need(len(assignments)==1 and isinstance(assignments[0].value,ast.Constant) and
         type(assignments[0].value.value) is int and assignments[0].value.value==32,
         'one_original_capacity')
    assignments[0].value=ast.Constant(value=64)
    return ast.fix_missing_locations(tree)


def module(raw):
    """Return a distinct module; never mutate the original imported module."""
    tree=transformed(raw)
    result=ModuleType(BASE_MODULE+'_capacity64')
    result.__file__=str(Path(__file__).resolve(strict=True))
    result.__package__=BASE_MODULE.rsplit('.',1)[0]
    exec(compile(tree,result.__file__,'exec'),result.__dict__)
    need(result.MAXIMUM_MEMBERS==PROFILE['maximum_members'] and
         result.MAXIMUM_SOURCE_BYTES==PROFILE['maximum_source_bytes'] and
         result.MAXIMUM_BUNDLE_BYTES==PROFILE['maximum_bundle_bytes'], 'unchanged_byte_budgets')
    result.capacity_profile=copy.deepcopy(PROFILE)
    return result


def declaration_scope(rows):
    """Describe the full validated set, without reading files or authorizing I/O."""
    need(type(rows) is list, 'declarations_type')
    canonical=(json.dumps(rows,sort_keys=True,separators=(',',':'),
                          ensure_ascii=False,allow_nan=False)+'\n').encode()
    need(len(canonical)<=1024**2,'declarations_bound')
    return dict(members=len(rows),total_source_bytes=sum(row['bytes'] for row in rows),
                ordered_declarations_sha256=hashlib.sha256(canonical).hexdigest(),
                native_execution_attested=False,scientific_execution_authorized=False)
