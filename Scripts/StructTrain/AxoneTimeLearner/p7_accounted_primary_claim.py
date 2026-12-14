"""Preserve permanent P7 identity while validating accounted-catalog metadata.

This projection grants neither a model run nor reuse of existing claims or
reservations. Its integration requires the complete published input matrix.
"""
import ast
import hashlib
from pathlib import Path
from types import ModuleType

BASE_BLOB = 'c57df132ad610e0bc7179e9829030d8ac564ef0e'
BASE_MODULE = 'robustness_primary_claim'
PROFILE = dict(kind='axone_P7_accounted_primary_claim_projection', schema_version=1,
    base_blob_oid=BASE_BLOB, metadata_key='accounted_parent_catalog',
    legacy_primary_identity_preserved=True, catalog_reference_validation_required=True,
    parent_admission_replaced=False, source_or_resource_change_allows_replay=False,
    existing_claims_released=False, scientific_execution_authorized=False)


def need(condition, reason):
    if not condition:raise ValueError('P7_accounted_claim_'+reason)


def project(science, reference_contract):
    """Catalog evidence changes neither the frozen parent nor its input batch."""
    need(type(science) is dict and callable(reference_contract), 'typed_projection')
    if 'accounted_parent_catalog' not in science:return science
    reference_contract(science['accounted_parent_catalog'])
    result = dict(science);del result['accounted_parent_catalog']
    return result


def transformed(raw):
    need(type(raw) is bytes and 0 < len(raw) <= 1024**2, 'base_size')
    raw = raw.replace(b'\r\n', b'\n')
    need(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest() == BASE_BLOB, 'base_source_changed')
    tree = ast.parse(raw)
    identity = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'identity']
    need(len(identity) == 1, 'one_identity_function')
    found = [(i, n) for i, n in enumerate(identity[0].body) if isinstance(n, ast.Assign) and
             [ast.unparse(t) for t in n.targets] == ['science']]
    need(len(found) == 1 and ast.unparse(found[0][1].value) == 'original_condition(condition)', 'original_science_projection')
    statement = ast.parse('science = ACCOUNTED_CATALOG_PROJECTION(science)').body[0]
    identity[0].body.insert(found[0][0]+1, statement)
    return ast.fix_missing_locations(tree)


def module(raw, *, base_path, reference_contract):
    """All original acquire/existing/archive/no-retry function bodies survive."""
    need(callable(reference_contract), 'explicit_catalog_validator')
    value = ModuleType(BASE_MODULE+'_accounted_catalog')
    value.__file__ = str(Path(base_path))
    value.ACCOUNTED_CATALOG_PROJECTION = lambda science:project(science, reference_contract)
    exec(compile(transformed(raw), value.__file__, 'exec'), value.__dict__)
    value.accounted_claim_profile = dict(PROFILE)
    return value
