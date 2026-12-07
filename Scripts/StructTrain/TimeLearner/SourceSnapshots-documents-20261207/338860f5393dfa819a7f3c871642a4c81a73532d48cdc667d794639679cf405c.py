"""Bound the I/O-only archive declaration; no experiment or source is created."""
import importlib.util
import os
from pathlib import Path
import unittest

path = Path(os.environ.get('TIMELEARNER_CLOSED_PRIMARY_WORKER',
    str(Path(__file__).resolve().parents[1]/'windows_closed_primary_archive.py')))
spec = importlib.util.spec_from_file_location('closed_primary_archive_declaration', path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
validate = module.validate_request
GIB = 1024**3


def declaration():
    return dict(kind='timelearner_windows_closed_primary_archive', schema_version=1,
        job_id='core12-primary-20261203', worker_root='D:/Projects/TimeLearnerWorker',
        actor='D:/Projects/TimeLearnerWorker/source', actor_commit='a'*40,
        output_root='D:/Projects/TimeLearnerWorker/jobs/core12-primary-20261203',
        worker_sha256='b'*64, inventory={}, archive_root='//archive/root',
        archive_marker={}, data2_root='//data2/root', data2_marker={},
        catalogue_relative_path='experiments/2026-12-03/Core12-primary.json',
        memory_bytes=2*GIB, maximum_output_bytes=2*GIB,
        maximum_archive_bytes=GIB, maximum_source_bytes=24*GIB,
        minimum_free_bytes=32*GIB, minimum_archive_free_bytes=8*GIB,
        minimum_data2_free_bytes=32*GIB, maximum_wall_seconds=7200,
        archive_policy={})


class ClosedWindowsPrimaryDeclaration(unittest.TestCase):
    def test_explicit_bounded_declaration(self):
        validate(declaration())

    def test_unknown_or_boolean_schema_is_rejected(self):
        for value in (True, 2, '1'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate(dict(declaration(), schema_version=value))

    def test_archive_cannot_exceed_declared_local_outputs(self):
        with self.assertRaises(ValueError):
            validate(dict(declaration(), maximum_archive_bytes=3*GIB))

    def test_local_and_external_floors_are_not_lowered(self):
        for key in ('minimum_free_bytes', 'minimum_archive_free_bytes',
                    'minimum_data2_free_bytes'):
            q = declaration(); q[key] -= 1
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate(q)

    def test_unbounded_or_noninteger_resource_is_rejected(self):
        for key, value in (('maximum_source_bytes', 25*GIB),
                           ('maximum_wall_seconds', 7201), ('memory_bytes', 4*GIB),
                           ('maximum_output_bytes', True), ('maximum_archive_bytes', 0)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate(dict(declaration(), **{key: value}))

    def test_catalogue_cannot_escape_named_experiment_area(self):
        for value in ('../outside.json', 'experiments/2026-12-03/../outside.json',
                      'experiments/2026-12-03/a/b.json'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate(dict(declaration(), catalogue_relative_path=value))

    def test_unknown_field_or_path_in_job_id_is_rejected(self):
        for q in (dict(declaration(), ignored=True), dict(declaration(), job_id='../case')):
            with self.assertRaises(ValueError):
                validate(q)

    def test_only_a_proven_closed_identity_is_accepted(self):
        owner = dict(pid=1234, creation_filetime='134400000000000000', executable='C:/model.exe')
        row = dict(identity=owner, original_identity_live=False)
        module.validate_closed_identity_observation(row, owner)
        for value in (True, None, 0):
            with self.subTest(value=value), self.assertRaises(ValueError):
                module.validate_closed_identity_observation(dict(row, original_identity_live=value), owner)

    def test_another_lifetime_cannot_borrow_the_closed_observation(self):
        owner = dict(pid=1234, creation_filetime='134400000000000000', executable='C:/model.exe')
        row = dict(identity=owner, original_identity_live=False)
        for changed in (dict(owner, creation_filetime='134400000000000001'),
                        dict(owner, pid=1235), dict(owner, executable='C:/other.exe')):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                module.validate_closed_identity_observation(row, changed)


if __name__ == '__main__':
    unittest.main()
