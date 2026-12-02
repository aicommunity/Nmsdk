"""Declaration boundaries; real import/evaluation is verified by native jobs."""
import os
from pathlib import Path
import runpy
import unittest


worker = Path(os.environ.get('TIMELEARNER_RECOGNITION_WORKER',
    str(Path(__file__).resolve().parents[1]/'windows_audited_pair_recognition.py')))
roles = runpy.run_path(str(worker), run_name='declared_recognition_cases')['case_roles']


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


if __name__ == '__main__':
    unittest.main()
