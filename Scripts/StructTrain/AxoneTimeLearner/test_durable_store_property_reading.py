"""Regress the native ModelIdentity property envelope, not a model simulation."""
import copy
import unittest

from Scripts.StructTrain.AxoneTimeLearner.durable_arbor_store_reading import digest, identity


def native_shape():
    # The numerical mask is illustrative here; the actual saved native image is
    # read separately. ModelIdentity.cpp always emits the mask alongside data.
    model = dict(schema_version=1, nodes=[dict(path='$', parameters=dict(
        NumSomaMembraneParts=dict(mask='1', binding=False,
            data=dict(type='signed_integer', value='2')))),
        dict(path='$.Soma1', parameters={}), dict(path='$.Soma2', parameters={})])
    return dict(valid=True, diagnostics=[], model=model, sha256=digest(model))


class DurableStorePropertyTests(unittest.TestCase):
    def test_native_property_metadata_is_retained_and_accepted(self):
        value = native_shape(); before = copy.deepcopy(value)
        self.assertEqual(identity(value, 2), value['sha256'])
        self.assertEqual(value, before)

    def test_full_channel_count_still_required(self):
        with self.assertRaisesRegex(ValueError, 'typed_soma_count'):
            identity(native_shape(), 4)

    def test_bound_count_cannot_replace_the_actual_scalar(self):
        value = native_shape()
        value['model']['nodes'][0]['parameters']['NumSomaMembraneParts']['binding'] = True
        value['sha256'] = digest(value['model'])
        with self.assertRaisesRegex(ValueError, 'typed_soma_count'):
            identity(value, 2)

    def test_foreign_scalar_type_remains_rejected(self):
        value = native_shape()
        value['model']['nodes'][0]['parameters']['NumSomaMembraneParts']['data']['type'] = 'unsigned_integer'
        value['sha256'] = digest(value['model'])
        with self.assertRaisesRegex(ValueError, 'typed_soma_count'):
            identity(value, 2)

    def test_missing_physical_soma_is_not_accepted(self):
        value = native_shape(); value['model']['nodes'].pop()
        value['sha256'] = digest(value['model'])
        with self.assertRaisesRegex(ValueError, 'physical_soma_roster'):
            identity(value, 2)

    def test_property_metadata_is_still_covered_by_the_digest(self):
        value = native_shape()
        value['model']['nodes'][0]['parameters']['NumSomaMembraneParts']['mask'] = '2'
        with self.assertRaisesRegex(ValueError, 'physical_image'):
            identity(value, 2)


if __name__ == '__main__':
    unittest.main()
