import unittest
from Scripts.StructTrain.TimeLearner.dendr_gallery_batch_audit import remaining_queue_errors

class PriorGalleryStop(unittest.TestCase):
    def setUp(self):
        self.reason="RuntimeError('Gallery batch stopped before further submission')"
        self.proof=dict(error=self.reason,native_model_calls=0,automatic_retry=False)
    def test_exact_prior_transition_is_accounted_for(self):
        self.assertEqual(remaining_queue_errors([self.reason],self.proof),[])
    def test_later_failure_cannot_be_hidden(self):
        self.assertEqual(remaining_queue_errors([self.reason,'publisher failed'],self.proof),['publisher failed'])
    def test_later_stop_cannot_be_hidden(self):
        self.assertEqual(remaining_queue_errors([self.reason,self.reason],self.proof),[self.reason])
    def test_nonprefix_error_is_refused(self):
        with self.assertRaises(Exception):remaining_queue_errors(['publisher failed',self.reason],self.proof)
    def test_nonstop_proof_is_refused(self):
        with self.assertRaises(Exception):remaining_queue_errors([self.reason],dict(self.proof,error='some failure'))
    def test_model_operation_or_automatic_retry_is_refused(self):
        for field,value in [('native_model_calls',1),('automatic_retry',True)]:
            with self.subTest(field=field),self.assertRaises(Exception):
                remaining_queue_errors([self.reason],dict(self.proof,**{field:value}))
    def test_missing_proof_fields_are_refused(self):
        with self.assertRaises(Exception):remaining_queue_errors([self.reason],dict(error=self.reason))

if __name__=='__main__':unittest.main()
