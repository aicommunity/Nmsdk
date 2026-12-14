"""Host resource boundaries and actual-entry audit; no model execution."""
import ast
import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import p7_control_host_profile as p


class HostProfileTests(unittest.TestCase):
    def test_observed_host_can_admit_ten_without_reducing_job_limits(self):
        # Actual host observation in assessment454; this is not a Native peak.
        self.assertTrue(p.resources_available(25716674560))
        self.assertFalse(p.resources_available(23*p.GIB-1))
        self.assertTrue(p.resources_available(23*p.GIB))
        self.assertFalse(p.resources_available(25716674560, active_compute=True))
        self.assertEqual(p.PROFILE['parallel_native_cases'], 10)
        self.assertEqual(p.PROFILE['group_reserved_memory_bytes'], 10*2*p.GIB+p.GIB//2)
        self.assertEqual(p.PROFILE['minimum_host_available_bytes'],
                         p.PROFILE['group_reserved_memory_bytes']+2*p.GIB+p.GIB//2)
        self.assertEqual(p.PROFILE['native_memory_bytes'], p.GIB)
        for invalid in (True, -1, 23.0):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                p.resources_available(invalid)

    def test_runtime_memory_floor_retains_a_real_host_reserve(self):
        self.assertIsNone(p.memory_stop_reason(2*p.GIB))
        self.assertEqual(p.memory_stop_reason(2*p.GIB-1), 'host_available_physical_below_2GiB')
        with self.assertRaises(ValueError):
            p.memory_stop_reason(False)

    def test_changed_frozen_algorithm_is_rejected_before_execution(self):
        for role, (name, oid) in p.BASE.items():
            raw = (p.SCRIPTS/name).read_bytes()
            self.assertEqual(p.checked_base(role, raw), raw.replace(b'\r\n', b'\n'))
            with self.subTest(role=role), self.assertRaisesRegex(ValueError, 'frozen_algorithm_changed'):
                p.transformed(role, raw+b'\n# even an AST-neutral source edit is a different base\n')

    def test_numerical_and_archive_algorithms_have_no_other_ast_changes(self):
        for role, (name, oid) in p.BASE.items():
            raw = (p.SCRIPTS/name).read_bytes();base = ast.parse(raw)
            actual, changes = p.transformed(role, raw)
            # Reverse only the declared three resource/entry differences.
            for node in ast.walk(actual):
                if role == 'controller' and isinstance(node, ast.keyword) and node.arg == 'minimum_free_memory_bytes':
                    node.value = ast.parse('4*GIB', mode='eval').body
                if role == 'controller' and isinstance(node, ast.keyword) and node.arg == 'entry' and ast.unparse(node.value) == 'Path(PROFILE_CONTROLLER_ENTRY)':
                    node.value = ast.parse('Path(__file__)', mode='eval').body
                if role == 'aggregate' and isinstance(node, ast.Assign) and [ast.unparse(t) for t in node.targets] == ['entry']:
                    node.value = ast.parse("source/c.b.h.SCRIPTS/'Analyze-Server15RobustnessControlAggregate.py'", mode='eval').body
            self.assertEqual(ast.dump(actual), ast.dump(base), role)
            self.assertEqual(len(changes), {'controller': 2, 'aggregate': 1, 'reader': 0, 'admission': 0}[role])

    def test_actual_owned_entries_keep_all_original_process_and_memory_checks(self):
        controller = p.SCRIPTS/p.BASE['controller'][0]
        reader = p.SCRIPTS/'Analyze-Server15RobustnessControlAggregate.py'
        self.assertEqual(p.actual_owned_entry(controller, 22*p.GIB, 64, 216000), p.OWN/p.ENTRIES['controller'])
        self.assertEqual(p.actual_owned_entry(reader, 2*p.GIB, 8, 3600), p.OWN/p.ENTRIES['reader'])
        for args in ((controller, 21*p.GIB, 64, 216000), (controller, 22*p.GIB, 96, 216000),
                     (reader, 2*p.GIB, 8, 3601)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                p.actual_owned_entry(*args)
        slot = p.SCRIPTS/'run_robustness_control_slot.py'
        self.assertEqual(p.actual_owned_entry(slot, 2*p.GIB, 16, 86700), slot)
        foreign = Path(r'C:\Projects\foreign\run_robustness_control_controller.py')
        self.assertEqual(p.actual_owned_entry(foreign, 22*p.GIB, 64, 216000), foreign)

    def test_group_readback_rejects_reduced_roster_or_unfunded_reservation(self):
        cap = dict(memory_capacity_bytes=21*p.GIB, coordinator_memory_bytes=p.GIB//2,
                   minimum_free_memory_bytes=2*p.GIB, minimum_free_disk_bytes=64*p.GIB, maximum_workers=10)
        manifest = dict(workers=[dict(memory_bytes=2*p.GIB, maximum_processes=16, maximum_wall_seconds=86700)
                                 for _ in range(10)], reserved_memory_bytes=20*p.GIB+p.GIB//2,
                        available_memory_bytes_before=22*p.GIB+p.GIB//2)
        p.check_group_capability(cap, manifest)
        variants = []
        m = copy.deepcopy(manifest);m['workers'].pop();variants.append((cap, m))
        m = copy.deepcopy(manifest);m['available_memory_bytes_before'] -= 1;variants.append((cap, m))
        m = copy.deepcopy(manifest);m['workers'][0]['memory_bytes'] = p.GIB;variants.append((cap, m))
        c = dict(cap, minimum_free_memory_bytes=p.GIB);variants.append((c, manifest))
        c = dict(cap, maximum_workers=3);variants.append((c, manifest))
        for index, (c, m) in enumerate(variants):
            with self.subTest(index=index), self.assertRaises(ValueError):
                p.check_group_capability(c, m)

    def test_staged_profile_cannot_start_model_without_operational_admission(self):
        binding = p.packet_binding()
        self.assertFalse(binding['standalone_runtime_authorization'])
        self.assertFalse(binding['scientific_P7_admitted'])
        with patch.object(sys, 'argv', [str(p.OWN/p.ENTRIES['controller'])]), \
             self.assertRaisesRegex(ValueError, 'operational_admission_not_installed'):
            p.main('controller')


if __name__ == '__main__':
    unittest.main()
