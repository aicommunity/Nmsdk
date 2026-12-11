"""Full quantity admission stays held while CAS path scopes serialize writers."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from Scripts.StructTrain.TimeLearner.dendr_cas_publication import acquire,release
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError


class CASPublication(unittest.TestCase):
    def test_real_ledger_two_quantities_and_serial_publication_paths(self):
        with TemporaryDirectory() as directory:
            root=Path(directory);(root/'objects').mkdir()
            main=Reservations(root/'main.sqlite3',capacity=dict(slots=2,memory_bytes=200,disk_bytes=200))
            volume=Reservations(root/'disk.sqlite3',capacity=dict(disk_bytes=200),disk_root=root)
            m=[];v=[]
            for n in range(2):
                m.append(main.reserve('work'+str(n),[dict(path=str(root/('work'+str(n))),access='write')],
                    demands=dict(slots=1,memory_bytes=100,disk_bytes=100)))
                v.append(volume.reserve('volume'+str(n),[dict(path=str(root/('pub'+str(n))),access='write')],demands=dict(disk_bytes=100)))
            self.assertEqual(volume.inspect()['available']['disk_bytes'],0)
            first=acquire(main,m[0]['token'],volume,v[0]['token'],root,'first',required_primary_bytes=100,monitor=lambda:None)
            self.assertEqual(volume.inspect()['available']['disk_bytes'],0)
            with self.assertRaisesRegex(ReservationError,'reservation_capacity_exhausted'):
                volume.reserve('excess',[dict(path=str(root/'excess'),access='write')],demands=dict(disk_bytes=1))
            calls=[]
            def finish_first():
                calls.append('wait');release(volume,first)
            second=acquire(main,m[1]['token'],volume,v[1]['token'],root,'second',required_primary_bytes=100,
                monitor=finish_first,pause=lambda _:None)
            self.assertEqual(calls,['wait']);self.assertEqual(volume.inspect()['reserved']['disk_bytes'],200)
            release(volume,second)
            for lease in v:volume.release(lease['token'],note='closed')
            for lease in m:main.release(lease['token'],note='closed')

    def mocks(self):
        main=Mock();volume=Mock()
        main.owned_lease.return_value=dict(demands=dict(slots=1,memory_bytes=4,disk_bytes=8))
        volume.owned_lease.return_value=dict(demands=dict(disk_bytes=3))
        volume.reserve.return_value=dict(token='cas')
        return main,volume

    def test_no_path_scope_without_positive_full_main_and_volume(self):
        for field in ('slots','memory_bytes','disk_bytes'):
            main,volume=self.mocks();main.owned_lease.return_value['demands'][field]=0
            with self.subTest(field=field),self.assertRaises(EvidenceError):
                acquire(main,'main',volume,'volume',Path('/archive'),'case',required_primary_bytes=3,monitor=lambda:None)
            volume.reserve.assert_not_called()
        main,volume=self.mocks();volume.owned_lease.return_value['demands']['disk_bytes']=2
        with self.assertRaises(EvidenceError):acquire(main,'main',volume,'volume',Path('/archive'),'case',required_primary_bytes=3,monitor=lambda:None)
        volume.reserve.assert_not_called()

    def test_capacity_or_ownership_error_is_never_retried(self):
        main,volume=self.mocks();volume.reserve.side_effect=ReservationError('reservation_capacity_exhausted')
        pause=Mock()
        with self.assertRaises(ReservationError):acquire(main,'main',volume,'volume',Path('/archive'),'case',required_primary_bytes=3,monitor=lambda:None,pause=pause)
        pause.assert_not_called();self.assertEqual(volume.reserve.call_count,1)

    def test_wait_is_finite_and_never_releases_someone_elses_reservation(self):
        main,volume=self.mocks();volume.reserve.side_effect=ReservationError('reservation_resource_conflict')
        with self.assertRaisesRegex(EvidenceError,'cas_publication_wait_budget_exhausted'):
            acquire(main,'main',volume,'volume',Path('/archive'),'case',required_primary_bytes=3,monitor=lambda:None,
                maximum_wait_seconds=1,clock=Mock(side_effect=[0,2]),pause=lambda _:None)
        volume.release.assert_not_called()


if __name__=='__main__':unittest.main()
