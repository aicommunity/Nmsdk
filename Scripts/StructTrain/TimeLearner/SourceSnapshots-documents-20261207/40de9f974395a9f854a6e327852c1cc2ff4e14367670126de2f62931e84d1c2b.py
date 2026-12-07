"""Declaration boundaries; real import/evaluation is verified by native jobs."""
import os
from pathlib import Path
import runpy
import unittest


worker = Path(os.environ.get('TIMELEARNER_RECOGNITION_WORKER',
    str(Path(__file__).resolve().parents[1]/'windows_audited_pair_recognition.py')))
production = runpy.run_path(str(worker), run_name='declared_recognition_cases')
roles = production['case_roles']
declared_memory = production['declared_memory']


class DeclaredCases(unittest.TestCase):
    def test_existing_pair(self):
        self.assertEqual(roles(dict(schema_version=1,
            cases=dict(asymrm_c1nf={}, tau_h0_cquarter={}))), ('asymrm_c1nf','tau_h0_cquarter'))

    def test_explicit_mixed_topology_names(self):
        self.assertEqual(roles(dict(schema_version=2,
            cases={'Classic-Rs-2000Hz':{}, 'Branch-Rs-2000Hz':{}})),
            ('Classic-Rs-2000Hz','Branch-Rs-2000Hz'))

    def test_single_case(self):
        self.assertEqual(roles(dict(schema_version=2,cases={'one':{}})), ('one',))

    def test_no_capacity_bypass(self):
        for cases in ({}, {'a':{},'b':{},'c':{}}, []):
            with self.subTest(cases=cases), self.assertRaises(ValueError):
                roles(dict(schema_version=2,cases=cases))

    def test_path_names_rejected(self):
        for name in ('../case', 'a/b', 'a\\b', 'C:case', '', 'a'*33):
            with self.subTest(name=name), self.assertRaises(ValueError):
                roles(dict(schema_version=2,cases={name:{}}))

    def test_existing_schema_cannot_change_pair(self):
        with self.assertRaises(ValueError):
            roles(dict(schema_version=1,cases={'Classic-Rs-2000Hz':{}}))

    def test_unknown_and_boolean_schema(self):
        for version in (True, False, 0, 3, '2'):
            with self.subTest(version=version), self.assertRaises(ValueError):
                roles(dict(schema_version=version,cases={'one':{}}))


class DeclaredMemory(unittest.TestCase):
    def request(self, cases, memory):
        return dict(schema_version=2, cases={name:{} for name in cases},
                    memory_bytes=memory*1024**3, child_memory_bytes=7*1024**3,
                    native_memory_bytes=4*1024**3)

    def test_one_state_keeps_native_and_child_limits_at_both_admissions(self):
        for memory in (10, 16):
            q = self.request(['one'], memory)
            self.assertEqual(declared_memory(q), memory*1024**3)
            self.assertEqual(q['child_memory_bytes'], 7*1024**3)
            self.assertEqual(q['native_memory_bytes'], 4*1024**3)

    def test_pair_cannot_use_single_state_memory(self):
        with self.assertRaisesRegex(ValueError, 'declared_memory'):
            declared_memory(self.request(['first', 'second'], 10))
        self.assertEqual(declared_memory(self.request(['first', 'second'], 16)), 16*1024**3)

    def test_serial_native_export_is_included_in_single_state_floor(self):
        for memory in (4, 7, 8, 9, 11, 17):
            with self.subTest(memory=memory), self.assertRaisesRegex(ValueError, 'declared_memory'):
                declared_memory(self.request(['one'], memory))

    def test_child_limits_and_numeric_type_cannot_bypass_admission(self):
        for field, value in (('memory_bytes', 10.*1024**3),
                             ('child_memory_bytes', 8*1024**3),
                             ('native_memory_bytes', 5*1024**3)):
            q = self.request(['one'], 10)
            q[field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'declared_memory'):
                declared_memory(q)


if __name__ == '__main__':
    unittest.main()
