"""Production cohort admission: aggregate RAM, physical CPU and retained disk."""
import copy
import unittest

from ..windows_parallel_frozen_cadence import admit_resources,declared_limits

GIB=1024**3


def request(n=6):
    return dict(schema_version=2,concurrency=n,memory_bytes=2*GIB+n*2560*1024**2,
        child_memory_bytes=2560*1024**2,native_memory_bytes=GIB,
        maximum_output_bytes=24*GIB,minimum_free_bytes=32*GIB,
        maximum_wall_seconds=82800,native_wall_seconds=7200)


class WindowsCadenceAdmissionTest(unittest.TestCase):
    def test_six_fits_observed_memory_seven_does_not(self):
        # 21.75 GiB available: six full child trees plus headroom fit;
        # seven require 22.5 GiB. Native is already inside each child.
        available=21*GIB+768*1024**2
        admit_resources(request(6),available,100*GIB,8)
        with self.assertRaisesRegex(ValueError,'parallel_cadence_admission'):
            admit_resources(request(7),available,100*GIB,8)

    def test_exact_aggregate_and_memory_headroom_boundary(self):
        for n in range(2,8):
            q=request(n);declared_limits(q)
            admit_resources(q,q['memory_bytes']+3*GIB,56*GIB,8)
            with self.assertRaises(ValueError):
                admit_resources(q,q['memory_bytes']+3*GIB-1,56*GIB,8)

    def test_disk_reserves_whole_series_even_at_two_children(self):
        for n in (2,7):
            q=request(n)
            with self.assertRaisesRegex(ValueError,'parallel_cadence_admission'):
                admit_resources(q,64*GIB,56*GIB-1,8)
            admit_resources(q,64*GIB,56*GIB,8)

    def test_logical_threads_cannot_replace_physical_core_inventory(self):
        q=request(7)
        for cores in (None,True,0,4,7):
            with self.subTest(cores=cores),self.assertRaisesRegex(ValueError,'physical_CPU'):
                admit_resources(q,64*GIB,100*GIB,cores)
        admit_resources(q,64*GIB,100*GIB,8)

    def test_legacy_request_keeps_its_original_four_and_fourteen_GiB(self):
        q=request(4);q.update(schema_version=1,memory_bytes=14*GIB)
        declared_limits(q);admit_resources(q,17*GIB,56*GIB)
        for change in (dict(concurrency=6),dict(memory_bytes=12*GIB)):
            with self.subTest(change=change),self.assertRaises(ValueError):declared_limits({**q,**change})

    def test_unknown_schema_and_non_integer_limits_are_refused(self):
        q=request()
        for version in (True,0,3,2.0):
            with self.assertRaises(ValueError):declared_limits({**q,'schema_version':version})
        for key in q:
            if key=='schema_version':continue
            for value in (True,False,float('nan'),1.0):
                with self.subTest(key=key,value=value),self.assertRaises(ValueError):
                    declared_limits({**q,key:value})

    def test_unmeasured_smaller_children_and_undersized_parent_are_refused(self):
        q=request()
        for change in (dict(child_memory_bytes=GIB),dict(native_memory_bytes=512*1024**2),
                       dict(memory_bytes=q['memory_bytes']-1),dict(concurrency=1),dict(concurrency=8)):
            with self.subTest(change=change),self.assertRaises(ValueError):declared_limits({**q,**change})

    def test_admission_does_not_modify_immutable_request(self):
        q=request();before=copy.deepcopy(q)
        admit_resources(q,32*GIB,100*GIB,8)
        self.assertEqual(q,before)


if __name__=='__main__':unittest.main()
