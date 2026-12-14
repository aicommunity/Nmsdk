"""Explicit entries for frozen full-scientific P7 algorithms.

Only source-view clauses, actual Python entries, producer metadata and the
already qualified group free-memory floor change. No numerical code changes.
Loading this module alone grants neither resource nor Native admission.
"""
import ast
from copy import deepcopy
import hashlib
import importlib.util
from pathlib import Path, PureWindowsPath
import sys

BASE = {
    'group': ('run_robustness_native_group.py', 'd9cec6fdc5ec2cf8bd49ed633b8c25b94e047e3e'),
    'matrix': ('run_robustness_group_matrix.py', 'ce396c84751c1f001ddadf2047f57876d74db97c'),
    'resume': ('robustness_group_resume.py', '4089b0da13e9b284f8a83c51837bc6ea9465c5af'),
    'archived': ('robustness_archived_group.py', '56f1d70fd5f160add6416cf8bcd32bce9770357f'),
    'case_reader': ('Analyze-Server15RobustnessBatch.py', 'a286279666f5f272ec39dc63ba06c7f10fc1cf1e'),
    'gate': ('Run-Server15NativeGate.py', 'cc13973db7a0054960a4dfb01be083a8ec58581d'),
}
ROLES = frozenset(('group', 'matrix', 'gate', 'case_reader'))
VIEW = PureWindowsPath(r'C:\Projects\nmsdk-axone-sdks\4683d09e-p7read-01')


def need(condition, reason):
    if not condition:raise ValueError('P7_scientific_entries_'+reason)


def checked(role, raw):
    need(role in BASE and type(raw) is bytes and 0 < len(raw) <= 1024**2, 'base_source')
    raw = raw.replace(b'\r\n', b'\n')
    need(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest() == BASE[role][1],
         'frozen_algorithm_changed')
    return raw


def expression(value):return ast.parse(value, mode='eval').body


def patch_expression(function, old, new, *, expected, label, changes):
    target, replacement = expression(old), expression(new)
    matches = 0
    class Replace(ast.NodeTransformer):
        def generic_visit(self, node):
            nonlocal matches
            if ast.dump(node) == ast.dump(target):
                matches += 1
                return ast.copy_location(deepcopy(replacement), node)
            return super().generic_visit(node)
    Replace().visit(function)
    need(matches == expected, label+'_exact_count')
    changes.extend([label]*matches)


def function(tree, name):
    found = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name]
    need(len(found) == 1, 'one_function_'+name)
    return found[0]


def owned_entries(tree, name, owner, original, replacement, expected, changes):
    matches = 0
    for node in ast.walk(function(tree, name)):
        if isinstance(node, ast.Call) and ast.unparse(node.func) == owner:
            entry = [k for k in node.keywords if k.arg == 'entry']
            need(len(entry) == 1 and ast.unparse(entry[0].value) == original, name+'_original_owned_entry')
            entry[0].value = expression(replacement);matches += 1
    need(matches == expected, name+'_owned_entry_count')
    changes.extend([name+'_owned_entry']*matches)


def transformed(role, raw):
    tree = ast.parse(checked(role, raw));changes = []
    def replace(name, old, new, count, label):
        patch_expression(function(tree, name), old, new, expected=count, label=label, changes=changes)
    if role == 'group':
        for name, root in (('context', 'args.root_commit'), ('slot', "r['root_commit']")):
            replace(name, "source == Path(r'C:\\Projects\\nmsdk-axone-sdks') / "+root+'[:8]',
                    'source == PROFILE_READ_VIEW', 1, name+'_read_view')
        worker = function(tree, 'worker');assignments = 0
        for node in ast.walk(worker):
            if isinstance(node, ast.Assign) and [ast.unparse(t) for t in node.targets] == ['entry']:
                need(ast.unparse(node.value) == 'x.source / h.SCRIPTS / Path(__file__).name', 'original_slot_entry')
                node.value = expression('Path(PROFILE_GROUP_ENTRY)');assignments += 1
        need(assignments == 1, 'one_slot_entry');changes.append('worker_slot_entry')
        replace('slot', "str(source / h.SCRIPTS / 'Run-Server15NativeGate.py')",
                'str(PROFILE_GATE_ENTRY)', 1, 'slot_gate_entry')
        owned_entries(tree, 'worker', 'OwnedWorker', "x.source / h.SCRIPTS / 'Analyze-Server15RobustnessBatch.py'",
                      'Path(PROFILE_CASE_READER_ENTRY)', 1, changes)
        owned_entries(tree, 'run', 'OwnedWorker', 'Path(__file__)', 'Path(PROFILE_GROUP_ENTRY)', 1, changes)
        reservations = 0
        for node in ast.walk(worker):
            if isinstance(node, ast.Call) and ast.unparse(node.func) == 'GroupReservation.create':
                floor = [k for k in node.keywords if k.arg == 'minimum_free_memory_bytes']
                need(len(floor) == 1 and ast.unparse(floor[0].value) == '4 * GIB', 'original_group_floor')
                floor[0].value = expression('2*GIB');reservations += 1
        need(reservations == 1, 'one_group_floor');changes.append('qualified_free_floor_2GiB')
        # Preserve the frozen algorithm producer and identify the actual entry
        # separately in the stage. Readers verify both, rather than relabelling
        # the wrapper as the file embedded into the compiled corpus.
        declarations = 0
        for node in ast.walk(worker):
            if isinstance(node, ast.Call) and ast.unparse(node.func) == 'dict':
                keys = [k.arg for k in node.keywords]
                if 'producer_sha256' in keys and 'native_group_complete' in keys:
                    producer = next(k for k in node.keywords if k.arg == 'producer_sha256')
                    need(ast.unparse(producer.value) == 'h.sha(Path(__file__).read_bytes())', 'original_group_producer')
                    node.keywords.append(ast.keyword(arg='base_producer_sha256', value=deepcopy(producer.value)))
                    producer.value = expression('h.sha(Path(PROFILE_GROUP_ENTRY).read_bytes())');declarations += 1
        need(declarations == 1, 'one_stage_producer');changes.append('actual_and_base_stage_producers')
    elif role == 'matrix':
        for name in ('recover', 'run'):
            owned_entries(tree, name, 'g.OwnedWorker', 'Path(__file__)', 'Path(PROFILE_MATRIX_ENTRY)', 1, changes)
    elif role == 'resume':
        replace('closed_coordinator', "source / h.SCRIPTS / 'run_robustness_native_group.py'",
                'Path(PROFILE_GROUP_ENTRY)', 1, 'closed_actual_coordinator_entry')
        replace('reader_evidence', "x.source / h.SCRIPTS / 'Analyze-Server15RobustnessBatch.py'",
                'Path(PROFILE_CASE_READER_ENTRY)', 1, 'closed_actual_reader_entry')
        owned_entries(tree, 'recovery_worker', 'group.OwnedWorker',
                      "x.source / h.SCRIPTS / 'Analyze-Server15RobustnessBatch.py'",
                      'Path(PROFILE_CASE_READER_ENTRY)', 1, changes)
        replace('reader_module', "h.load('P7_resume_batch_reader', source / h.SCRIPTS / 'Analyze-Server15RobustnessBatch.py')",
                'PROFILE_CASE_READER_MODULE(source)', 1, 'fresh_actual_reader_algorithm')
    elif role == 'archived':
        replace('startup', 'source / h.SCRIPTS / COORDINATOR', 'Path(PROFILE_GROUP_ENTRY)', 1, 'startup_actual_entry')
        replace('native_stage', 'source / h.SCRIPTS / COORDINATOR', 'Path(PROFILE_GROUP_ENTRY)', 2,
                'closed_slot_and_stage_actual_entry')
        # The original producer check now selects the wrapper. Add the separate
        # frozen-algorithm check before interpreting any stage/group evidence.
        stage = function(tree, 'native_stage');matches = 0
        for node in ast.walk(stage):
            if isinstance(node, ast.Call) and ast.unparse(node.func) == 'need' and len(node.args) == 2 and \
                    isinstance(node.args[1], ast.Constant) and node.args[1].value == 'native_stage_producer':
                node.args[0] = ast.BoolOp(op=ast.And(), values=[node.args[0], expression(
                    "report.get('base_producer_sha256') == h.sha((source / h.SCRIPTS / COORDINATOR).read_bytes())")])
                matches += 1
        need(matches == 1, 'one_base_stage_producer');changes.append('base_stage_producer_retained')
    elif role == 'case_reader':
        initial = function(tree, 'initial_result');returns = [n for n in ast.walk(initial) if isinstance(n, ast.Return)]
        need(len(returns) == 1 and isinstance(returns[0].value, ast.Dict), 'one_initial_reader_result')
        value = returns[0].value;indices = [i for i, key in enumerate(value.keys) if isinstance(key, ast.Constant) and key.value == 'producer_sha256']
        need(len(indices) == 1, 'one_reader_producer');position = indices[0]
        need(ast.unparse(value.values[position]) == 'h.sha(Path(__file__).read_bytes())', 'original_reader_producer')
        value.keys.append(ast.Constant('base_producer_sha256'));value.values.append(deepcopy(value.values[position]))
        value.values[position] = expression('h.sha(Path(PROFILE_CASE_READER_ENTRY).read_bytes())')
        changes.append('actual_and_base_reader_producers')
    else:
        need(role == 'gate', 'known_role')
    return ast.fix_missing_locations(tree), tuple(changes)


def load_base(role, name, *, source, entries, case_reader_module=None):
    """Caller binds source bytes/actors/closed control and installs input scope.

    Import aliases and kernel ownership remain explicit caller responsibilities.
    Original __file__ stays the frozen algorithm location, while OwnedWorker
    requests and producer metadata use the actual separately recorded entries.
    """
    need(role in BASE and type(name) is str and name.isidentifier() and name != '__main__', 'nonexecuting_import_role')
    need(PureWindowsPath(source) == VIEW and set(entries) == ROLES and
         len({str(PureWindowsPath(path)).casefold() for path in entries.values()}) == 4 and
         all(PureWindowsPath(path).is_absolute() and
             PureWindowsPath(path).suffix == '.py' and
             PureWindowsPath(path).parent == PureWindowsPath(entries['group']).parent and
             PureWindowsPath(path).parent.parent == PureWindowsPath(r'C:\Projects\nmsdk-axone-control')
             for path in entries.values()), 'explicit_actor_directory')
    need(role != 'resume' or callable(case_reader_module), 'explicit_fresh_reader_loader')
    path = Path(source)/'Scripts/StructTrain/AxoneTimeLearner'/BASE[role][0]
    tree, changes = transformed(role, path.read_bytes())
    spec = importlib.util.spec_from_file_location(name, path);module = importlib.util.module_from_spec(spec)
    module.PROFILE_READ_VIEW = Path(source)
    for entry_role, entry in entries.items():setattr(module, 'PROFILE_'+entry_role.upper()+'_ENTRY', str(entry))
    module.PROFILE_CASE_READER_MODULE = case_reader_module
    sys.modules[name] = module
    exec(compile(tree, str(path), 'exec'), module.__dict__)
    module.__axone_scientific_entries__ = dict(base_file=str(path), base_blob=BASE[role][1],
        actual_entries={k:str(v) for k,v in entries.items()}, ast_changes=changes,
        source_view=str(source), native_execution_authorized=False)
    return module
