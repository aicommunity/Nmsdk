"""Ten source controls for full P7 entries; no model, compiler or fake archive."""
import ast
from copy import deepcopy
from pathlib import Path
import unittest

import p7_scientific_actor_entries as adapter

ACTUAL = None


def dump(node):return ast.dump(node, include_attributes=False)


def functions(tree):return {node.name:node for node in tree.body if isinstance(node, ast.FunctionDef)}


def value(tree, target):
    found = [n.value for n in ast.walk(tree) if isinstance(n, ast.Assign) and [ast.unparse(t) for t in n.targets] == [target]]
    if len(found) != 1:raise AssertionError('one original assignment required: '+target)
    return found[0]


class ScientificEntries(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if ACTUAL is None:raise RuntimeError('real_server15_frozen_source_context_required')
        cls.x = ACTUAL
        cls.original = {role:ast.parse(adapter.checked(role, raw)) for role, raw in ACTUAL['sources'].items()}
        cls.projected = {role:adapter.transformed(role, raw) for role, raw in ACTUAL['sources'].items()}

    def unchanged(self, role, excluded):
        before, after = map(functions, (self.original[role], self.projected[role][0]))
        self.assertEqual(set(before), set(after))
        for name in set(before)-set(excluded):
            with self.subTest(role=role, function=name):self.assertEqual(dump(before[name]), dump(after[name]))

    def test_six_real_frozen_roles_compile_without_executing_them(self):
        self.assertEqual(set(self.projected), set(adapter.BASE))
        for role, (tree, changes) in self.projected.items():
            with self.subTest(role=role):
                compile(tree, str(self.x['source']/adapter.BASE[role][0]), 'exec')
                self.assertEqual(set(functions(tree)), set(functions(self.original[role])))
                self.assertEqual(bool(changes), role != 'gate')
        self.assertEqual(dump(self.original['gate']), dump(self.projected['gate'][0]))

    def test_mutated_frozen_sources_are_rejected_for_all_six_roles(self):
        for role, raw in self.x['sources'].items():
            with self.subTest(role=role):
                with self.assertRaisesRegex(ValueError, 'frozen_algorithm_changed'):
                    adapter.transformed(role, raw+b'\n# changed producer\n')

    def test_only_canonical_line_endings_are_normalized(self):
        for role, raw in self.x['sources'].items():
            with self.subTest(role=role):
                changed, ledger = adapter.transformed(role, raw.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n'))
                self.assertEqual(dump(changed), dump(self.projected[role][0]))
                self.assertEqual(ledger, self.projected[role][1])

    def test_group_parent_admission_quantity_and_numerical_arguments_are_unchanged(self):
        self.unchanged('group', ('context', 'slot', 'worker', 'run'))
        before, after = map(functions, (self.original['group'], self.projected['group'][0]))
        self.assertEqual(dump(value(before['slot'], 'argv')), dump(value(after['slot'], 'argv')))
        self.assertEqual(dump(value(before['worker'], 'specifications[case]')),
                         dump(value(after['worker'], 'specifications[case]')))
        # All original OwnedWorker resource arguments remain: only entry varies.
        def limits(tree):
            return [[(k.arg, dump(k.value)) for k in n.keywords if k.arg != 'entry']
                    for n in ast.walk(tree) if isinstance(n, ast.Call) and ast.unparse(n.func) == 'OwnedWorker']
        self.assertEqual(limits(self.original['group']), limits(self.projected['group'][0]))

    def test_group_routes_both_source_clauses_and_all_actual_children(self):
        tree, changes = self.projected['group']
        self.assertEqual(len(changes), 8)
        text = ast.unparse(tree)
        self.assertEqual(text.count('source == PROFILE_READ_VIEW'), 2)
        command = value(functions(tree)['slot'], 'command')
        self.assertEqual(ast.unparse(command.elts[4]), 'str(PROFILE_GATE_ENTRY)')
        self.assertEqual(ast.unparse(value(functions(tree)['worker'], 'entry')), 'Path(PROFILE_GROUP_ENTRY)')
        reservation = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and ast.unparse(n.func) == 'GroupReservation.create']
        self.assertEqual(len(reservation), 1)
        original_reservation = [n for n in ast.walk(self.original['group']) if isinstance(n, ast.Call) and ast.unparse(n.func) == 'GroupReservation.create'][0]
        old = {k.arg:ast.unparse(k.value) for k in original_reservation.keywords}
        actual = {k.arg:ast.unparse(k.value) for k in reservation[0].keywords}
        self.assertEqual(old['minimum_free_memory_bytes'], '4 * GIB')
        self.assertEqual(actual, dict(old, minimum_free_memory_bytes='2 * GIB'))

    def test_matrix_preserves_all1674_groups_and_recovery_without_native_replay(self):
        self.unchanged('matrix', ('recover', 'run'))
        before, after = self.original['matrix'], self.projected['matrix'][0]
        def owned(tree):
            return [[(k.arg, dump(k.value)) for k in n.keywords if k.arg != 'entry']
                    for n in ast.walk(tree) if isinstance(n, ast.Call) and ast.unparse(n.func) == 'g.OwnedWorker']
        self.assertEqual(owned(before), owned(after))
        entries = [ast.unparse(k.value) for n in ast.walk(after) if isinstance(n, ast.Call) and
                   ast.unparse(n.func) == 'g.OwnedWorker' for k in n.keywords if k.arg == 'entry']
        self.assertEqual(entries, ['Path(PROFILE_MATRIX_ENTRY)']*2)

    def test_resume_retains_partial_native_refusal_and_selects_actual_fresh_reader(self):
        self.unchanged('resume', ('closed_coordinator', 'reader_evidence', 'recovery_worker', 'reader_module'))
        current = functions(self.projected['resume'][0])
        returned = [n.value for n in ast.walk(current['reader_module']) if isinstance(n, ast.Return)]
        self.assertEqual([ast.unparse(n) for n in returned], ['PROFILE_CASE_READER_MODULE(source)'])
        self.assertEqual(len(self.projected['resume'][1]), 4)

    def test_actual_producer_never_overwrites_frozen_algorithm_identity(self):
        group = functions(self.projected['group'][0])['worker']
        declarations = [n for n in ast.walk(group) if isinstance(n, ast.Call) and ast.unparse(n.func) == 'dict' and
                        {'native_group_complete', 'producer_sha256'} <= {k.arg for k in n.keywords}]
        self.assertEqual(len(declarations), 1)
        declaration = {k.arg:ast.unparse(k.value) for k in declarations[0].keywords}
        self.assertEqual(declaration['producer_sha256'], 'h.sha(Path(PROFILE_GROUP_ENTRY).read_bytes())')
        self.assertEqual(declaration['base_producer_sha256'], 'h.sha(Path(__file__).read_bytes())')
        initial = functions(self.projected['case_reader'][0])['initial_result']
        result = [n.value for n in ast.walk(initial) if isinstance(n, ast.Return)][0]
        fields = {k.value:ast.unparse(v) for k, v in zip(result.keys, result.values)}
        self.assertEqual(fields['producer_sha256'], 'h.sha(Path(PROFILE_CASE_READER_ENTRY).read_bytes())')
        self.assertEqual(fields['base_producer_sha256'], 'h.sha(Path(__file__).read_bytes())')
        self.unchanged('case_reader', ('initial_result',))

    def test_archived_group_still_requires_both_producers_and_all_original_boundaries(self):
        self.unchanged('archived', ('startup', 'native_stage'))
        stage = functions(self.projected['archived'][0])['native_stage']
        checks = [n for n in ast.walk(stage) if isinstance(n, ast.Call) and ast.unparse(n.func) == 'need' and
                  len(n.args) == 2 and isinstance(n.args[1], ast.Constant) and n.args[1].value == 'native_stage_producer']
        self.assertEqual(len(checks), 1)
        condition = checks[0].args[0]
        self.assertIsInstance(condition, ast.BoolOp)
        self.assertIsInstance(condition.op, ast.And)
        self.assertEqual(len(condition.values), 2)
        self.assertIn('PROFILE_GROUP_ENTRY', ast.unparse(condition.values[0]))
        self.assertIn("report.get('base_producer_sha256')", ast.unparse(condition.values[1]))
        self.assertIn('source / h.SCRIPTS / COORDINATOR', ast.unparse(condition.values[1]))

    def test_loader_refuses_wrong_source_duplicate_entries_and_executing_import(self):
        entries = {role:Path(r'C:\Projects\nmsdk-axone-control\p7-scientific-entries469-source-01')/(role+'.py')
                   for role in adapter.ROLES}
        for kwargs in (dict(name='__main__'), dict(role='unknown'), dict(source=Path(r'C:\other-source')),
                       dict(entries={k:entries['group'] for k in entries})):
            arguments = dict(role='group', name='P7_source_test_only', source=Path(adapter.VIEW), entries=entries)
            arguments.update(kwargs)
            with self.subTest(change=kwargs):
                with self.assertRaises(ValueError):adapter.load_base(**arguments)
        with self.assertRaisesRegex(ValueError, 'explicit_fresh_reader_loader'):
            adapter.load_base('resume', 'P7_source_test_only', source=Path(adapter.VIEW), entries=entries)


if __name__ == '__main__':raise SystemExit('Use the bounded server15 source qualifier')
