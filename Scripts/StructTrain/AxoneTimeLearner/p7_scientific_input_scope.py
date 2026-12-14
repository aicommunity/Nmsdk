"""Exact input128 routing for the complete declared P7 scientific matrix.

This module selects a bundle validator. It neither admits Native execution
nor replaces the parent, group, resource, source or kernel-Job checks.
The immutable control466 route and historical32 route remain separate.
"""
from collections import Counter
from contextlib import contextmanager
from copy import deepcopy
import hashlib
import importlib
import json
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import sys

MIB = 1024**2
MAXIMUM_MEMBERS = 128
BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/'
DYNAMIC = ('main_capacity_ticket', 'P7_primary_claim', 'group_ticket',
           'group_manifest', 'group_slot_registration', 'group_capability',
           'group_runtime_inventory', 'P7_group_scientific_binding')


def need(condition, reason):
    if not condition:
        raise ValueError('P7_scientific_input_scope_'+reason)


def checked_json(reference, load):
    need(type(reference) is dict and set(reference) == {'workspace_path', 'bytes', 'sha256'},
         'source_record_schema')
    name = reference['workspace_path']
    need(type(name) is str and PurePosixPath(name).as_posix() == name and
         not PurePosixPath(name).is_absolute() and '\\' not in name and
         all(p not in ('', '.', '..') for p in name.split('/')) and
         type(reference['bytes']) is int and 0 < reference['bytes'] <= MIB and
         type(reference['sha256']) is str and re.fullmatch('[0-9a-f]{64}', reference['sha256']),
         'canonical_bounded_source_record')
    raw = load(name)
    need(type(raw) is bytes and len(raw) == reference['bytes'] and
         hashlib.sha256(raw).hexdigest() == reference['sha256'], 'source_record_bytes')
    return json.loads(raw)


def _integer(value, expected):
    return type(value) is int and value == expected


class ScientificScope:
    """All16740 exact prospective NativeChecks paths, never a prefix allowlist."""

    def __init__(self, index, load, root_commit, data_root, pending):
        need(type(root_commit) is str and re.fullmatch('[0-9a-f]{40}', root_commit), 'execution_root')
        root = PureWindowsPath(data_root)
        need(root.is_absolute() and root.drive.casefold() == 'e:' and
             str(root) == str(data_root) and all(p not in ('.', '..') for p in root.parts), 'canonical_data_root')
        need(index.get('kind') == 'axone_robustness_native_group_plan_index' and
             _integer(index.get('schema_version'), 1) and index.get('runtime_execution_allowed') is False and
             index.get('scope') == 'all-310-parents-v1' and _integer(index.get('model_count'), 310) and
             _integer(index.get('source_task_count'), 16740) and _integer(index.get('group_count'), 1674) and
             type(index.get('groups')) is list and len(index['groups']) == 1674, 'whole_declared_index')
        self.root_commit = root_commit
        self.data_root = root
        self._rows = {}
        self._case_rows = {}
        self._group_records = []
        case_ids = []
        for ordinal, reference in enumerate(index['groups']):
            need(reference.get('workspace_path') == BASE+f'window-group-plan-v1/groups/group{ordinal:04d}.json',
                 'ordered_group_record')
            group = checked_json(reference, load)
            selection = pending(group)
            need(_integer(group['ordinal'], ordinal) and group['id'] == f'group{ordinal:04d}' and
                 selection['runtime_execution_allowed'] is False and
                 selection['reuse_evidence_verified'] is False and
                 selection['primary_claims_acquired'] is False and
                 not selection['reuse_requested_case_ids'] and
                 selection['pending_tasks'] == selection['declared_tasks'] and
                 len(selection['declared_tasks']) == 10, 'whole_pending_group')
            self._group_records.append(deepcopy(reference))
            for slot, task in enumerate(selection['declared_tasks']):
                case = task['case_id']
                need(type(case) is str and re.fullmatch('[A-Za-z0-9_]+__batch[0-9]{3}', case) and
                     task['condition_record'].get('workspace_path') == BASE+'window-batches-v1/conditions/'+case+'.json',
                     'exact_condition_identity')
                model, batch = case.rsplit('__', 1)
                need(0 <= int(batch[5:]) < 54, 'declared_batch_number')
                attempt = f'p7g-{root_commit[:8]}-{group["id"]}-c{slot:02d}-01'
                gate = root/'NativeChecks'/attempt
                key = str(gate).casefold()
                need(key not in self._rows and case not in self._case_rows, 'duplicate_case_or_gate')
                row = dict(case_id=case, model_id=model, group_id=group['id'], group_ordinal=ordinal,
                           slot_ordinal=slot, attempt_id=attempt, gate=str(gate),
                           condition_record=deepcopy(task['condition_record']),
                           protocol_record=deepcopy(task['protocol_record']),
                           group_record=deepcopy(reference))
                self._rows[key] = row
                self._case_rows[case] = row
                case_ids.append(case)
        counts = Counter(row['model_id'] for row in self._rows.values())
        need(case_ids == sorted(set(case_ids)) and len(case_ids) == 16740 and
             len(counts) == 310 and set(counts.values()) == {54}, 'whole310_by54_matrix')
        self._models = frozenset(counts)

    def summary(self):
        ordered = [self._case_rows[case] for case in sorted(self._case_rows)]
        digest = hashlib.sha256((json.dumps(ordered, sort_keys=True, separators=(',', ':'))+'\n').encode()).hexdigest()
        return dict(kind='axone_P7_scientific_exact_input_scope', schema_version=1,
                    root_commit=self.root_commit, data_root=str(self.data_root),
                    groups=1674, cases=16740, parents=310, batches_per_parent=54,
                    ordered_scope_sha256=digest, dynamic_roles=list(DYNAMIC),
                    scientific_maximum_members=128, control_maximum_members=64, historical_maximum_members=32,
                    runtime_execution_authorized=False, resources_reserved=False)

    def case(self, case_id):
        need(case_id in self._case_rows, 'undeclared_case')
        return deepcopy(self._case_rows[case_id])

    def lookup(self, gate):
        path = PureWindowsPath(gate)
        need(path.is_absolute() and all(p not in ('.', '..') for p in path.parts), 'absolute_gate_path')
        # Reject aliases before dispatch. The caller still performs physical
        # reparse-point/private-path checks through the original bundler.
        need(str(gate) == str(path), 'canonical_gate_spelling')
        row = self._rows.get(str(path).casefold())
        if row is not None:
            need(str(path) == row['gate'], 'exact_declared_gate_spelling')
            return deepcopy(row)
        # A miss inside the scientific namespace is an error, never a reason
        # to silently fall back to the historical32 validator.
        need(not path.name.casefold().startswith('p7g-'), 'unknown_scientific_gate')
        return None

    def validate_counts(self, proof, counts):
        need(proof.get('complete') is True and proof.get('finished') is True and
             proof.get('all310_actual_static_inputs_checked') is True and
             proof.get('all54_same_parent_inputs') is True and
             _integer(proof.get('conditions_checked'), 16740) and
             _integer(proof.get('parents_resolved'), 310) and
             _integer(proof.get('parent_error_count'), 0) and
             type(proof.get('maximum_projected_scientific_members')) is int and
             1 <= proof['maximum_projected_scientific_members'] <= MAXIMUM_MEMBERS and
             type(proof.get('maximum_members64_sufficient_for_all310')) is bool and
             proof['maximum_members64_sufficient_for_all310'] == (proof['maximum_projected_scientific_members'] <= 64) and
             proof.get('dynamic_roles') == list(DYNAMIC) and
             proof.get('dynamic_bytes_not_yet_measured') is True and
             proof.get('dynamic_source_byte_budget_checked_only_by_future_actual_gate') is True and
             proof.get('scientific_P7_admitted') is False and
             proof.get('models_executed') is False and proof.get('compiler_executed') is False,
             'complete_actual_capacity_audit_required')
        need(type(counts) is dict and counts.get('errors') == [] and
             type(counts.get('rows')) is list and len(counts['rows']) == 310, 'complete_capacity_rows')
        rows = {}
        for row in counts['rows']:
            model = row['model_id']
            need(model in self._models and model not in rows and _integer(row['batches'], 54) and
                 row['representative'] in self._case_rows and
                 self._case_rows[row['representative']]['model_id'] == model and
                 type(row['static_members']) is int and 1 <= row['static_members'] <= MAXIMUM_MEMBERS-len(DYNAMIC) and
                 type(row['static_bytes']) is int and 0 < row['static_bytes'] <= 32*MIB and
                 _integer(row['projected_scientific_members'], row['static_members']+len(DYNAMIC)) and
                 type(row['maximum_members64_fits']) is bool and
                 row['maximum_members64_fits'] == (row['projected_scientific_members'] <= 64), 'actual_parent_capacity_row')
            rows[model] = deepcopy(row)
        need(set(rows) == self._models and
             proof['maximum_projected_scientific_members'] == max(r['projected_scientific_members'] for r in rows.values()) and
             proof['maximum_static_bytes'] == max(r['static_bytes'] for r in rows.values()), 'capacity_totals_match_all310')
        # The caller binds proof/counts bytes and the closed owned job. These
        # dictionaries alone do not prove execution or authorize a model.
        return rows


def validate_created_rows(capacity, bundler, rows, static_rows, expected_count):
    """Require every actual parent declaration and all eight dynamic roles."""
    bundler.validate_rows(rows)
    bundler.validate_rows(static_rows)
    need(type(expected_count) is int and len(static_rows) == expected_count and
         not set(DYNAMIC) & {r['name'] for r in static_rows}, 'expected_static_set')
    dynamic = [r for r in rows if r['name'] in DYNAMIC]
    need([r['name'] for r in dynamic] == list(DYNAMIC) and
         [r for r in rows if r['name'] not in DYNAMIC] == static_rows and
         len(rows) == len(static_rows)+len(DYNAMIC), 'full_actual_static_and_dynamic_inputs')
    return capacity.declaration_scope(rows)


@contextmanager
def installed_bundle(scope, adapter, capacity, raw, *, control_capacity, control_scope,
                     verify_scientific, verify_control, create_scientific=None):
    """Compose exact science/control routes; retain original historical32.

    A science callback must bind its receipt to this exact selected row.
    Creating a bundle is forbidden in reader-only use. No error falls back.
    """
    need(all(callable(f) for f in (control_scope, verify_scientific, verify_control)), 'explicit_route_callbacks')
    need(capacity.BASE_MODULE == control_capacity.BASE_MODULE and capacity.BASE_BLOB == control_capacity.BASE_BLOB,
         'same_original_package_format')
    original = importlib.import_module(capacity.BASE_MODULE)
    package = importlib.import_module(capacity.BASE_MODULE.rsplit('.', 1)[0])
    need(package.native_input_bundle is original and original.MAXIMUM_MEMBERS == 32, 'original_historical_package')
    science = capacity.module(raw);control = control_capacity.module(raw)
    need(science.MAXIMUM_MEMBERS == 128 and control.MAXIMUM_MEMBERS == 64 and
         science.MAXIMUM_SOURCE_BYTES == control.MAXIMUM_SOURCE_BYTES == 32*MIB and
         science.MAXIMUM_BUNDLE_BYTES == control.MAXIMUM_BUNDLE_BYTES == 64*MIB, 'three_explicit_capacity_profiles')
    original_science_verify, original_science_create = science.verify_gate, science.create

    def verify(gate):
        gate = Path(gate);row = scope.lookup(gate);is_control = control_scope(gate)
        need(type(is_control) is bool and not (row is not None and is_control), 'disjoint_exact_scopes')
        if row is not None:
            result = original_science_verify(gate)
            verify_scientific(gate, row)
        elif is_control:
            result = control.verify_gate(gate)
            verify_control(gate)
        else:
            result = original.verify_gate(gate)
        return result

    def create(rows, destination):
        destination = Path(destination)
        row = scope.lookup(destination.parent)
        need(row is not None and callable(create_scientific) and
             destination.name == 'external-inputs.bundle.json', 'explicit_scientific_creation_only')
        declaration = original_science_create(rows, destination)
        create_scientific(rows, destination, declaration, row)
        return declaration

    science.create, science.verify_gate = create, verify
    sys.modules[capacity.BASE_MODULE] = science;package.native_input_bundle = science
    try:yield science
    finally:
        need(sys.modules[capacity.BASE_MODULE] is science and package.native_input_bundle is science,
             'adapted_alias_changed')
        sys.modules[capacity.BASE_MODULE] = original;package.native_input_bundle = original
