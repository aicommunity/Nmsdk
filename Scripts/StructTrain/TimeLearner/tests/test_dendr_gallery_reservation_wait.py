"""Finite admission races must not turn into a second destructive operation."""
import unittest
from Scripts.StructTrain.TimeLearner.dendr_gallery_retirement import reserve_with_wait
from Scripts.StructTrain.TimeLearner.resource_reservations import ReservationError


class AdmissionWait(unittest.TestCase):
    def run_case(self, failures, limit=3):
        class Registry:
            calls=0
            def reserve(registry,*args,**kwargs):
                registry.calls+=1
                if failures:
                    raise ReservationError(failures.pop(0))
                return dict(token='owned')
        registry=Registry(); elapsed=[0.]; beats=[]
        def sleep(seconds):elapsed[0]+=seconds
        def run():
            return reserve_with_wait(registry,'attempt',[],demands=dict(slots=1),ttl_seconds=600,
                maximum_wait_seconds=limit,clock=lambda:elapsed[0],sleep=sleep,heartbeat=lambda:beats.append(elapsed[0]))
        return registry,elapsed,beats,run

    def test_conflict_then_capacity_then_one_success(self):
        r,t,b,run=self.run_case(['reservation_resource_conflict','reservation_capacity_exhausted'])
        self.assertEqual(run(),dict(token='owned'))
        self.assertEqual((r.calls,t[0],len(b)),(3,2.,2))

    def test_persistent_conflict_stops_at_exact_deadline(self):
        r,t,b,run=self.run_case(['reservation_resource_conflict']*10)
        with self.assertRaisesRegex(ReservationError,'reservation_resource_conflict'):run()
        self.assertEqual((r.calls,t[0],len(b)),(4,3.,3))

    def test_unknown_reservation_error_is_not_retried(self):
        r,t,b,run=self.run_case(['reservation_owner_invalid'])
        with self.assertRaisesRegex(ReservationError,'reservation_owner_invalid'):run()
        self.assertEqual((r.calls,t[0],b),(1,0.,[]))

    def test_no_wait_or_heartbeat_after_immediate_success(self):
        r,t,b,run=self.run_case([])
        self.assertEqual(run(),dict(token='owned'))
        self.assertEqual((r.calls,t[0],b),(1,0.,[]))


if __name__=='__main__':unittest.main()
