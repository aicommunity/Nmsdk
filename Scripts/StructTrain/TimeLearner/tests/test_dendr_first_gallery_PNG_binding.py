"""The missing legacy source name is never inferred for a different object."""
import unittest
from Scripts.StructTrain.TimeLearner.dendr_gallery_PNG_extract import publication_source_job, validate_publication


class FirstGalleryBinding(unittest.TestCase):
    def setUp(self):
        self.ref = dict(sha256='1201b348f21bec109b4142bc862383ff26fb8d95ce57f3c61f3ab4da2dcf6a1b',
                        bytes=3266, study_id='dendr-timelearner2')
        self.pub = dict(execution='completed', validity='valid', observations=17,
                        renderer_invocations=34, native_model_calls=0)
        self.job = 'first-cal-gallery-20261210-a1'

    def test_exact_legacy_binding_and_profile(self):
        self.assertEqual(publication_source_job(self.pub, self.ref), self.job)
        self.assertEqual(validate_publication(self.pub, self.ref, self.job),
                         'exact_pinned_first_Classic_Ns_1nF_480ms')
        self.assertNotIn('source_job', self.pub)

    def test_each_reference_identity_component_is_required(self):
        for field, value in (('sha256', '0'*64), ('bytes', 3267), ('study_id', 'other')):
            ref = dict(self.ref, **{field: value})
            with self.subTest(field=field), self.assertRaises(ValueError):
                publication_source_job(self.pub, ref)

    def test_exact_object_cannot_relabel_source_or_incomplete_execution(self):
        for field, value in (('execution', 'failed'), ('validity', 'invalid'),
                             ('observations', 16), ('renderer_invocations', 33), ('native_model_calls', 1)):
            pub = dict(self.pub, **{field: value})
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_publication(pub, self.ref, self.job)
        with self.assertRaises(ValueError):
            validate_publication(self.pub, self.ref, 'another-job')

    def test_existing_modern_source_binding_remains_required(self):
        pub = dict(self.pub, kind='dendr_timelearner2_closed_gallery_publication', source_job='modern-job')
        self.assertEqual(validate_publication(pub, self.ref, 'modern-job'), 'typed_closed_Cal')
        with self.assertRaises(ValueError):
            validate_publication(pub, self.ref, self.job)
        del pub['source_job']
        with self.assertRaises(ValueError):
            validate_publication(pub, self.ref, self.job)


if __name__ == '__main__':
    unittest.main()
