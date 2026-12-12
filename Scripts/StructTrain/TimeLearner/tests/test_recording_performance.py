import unittest
from ..recording_performance import _parse_linux_metrics


class RecordingPerformanceTest(unittest.TestCase):
    def fixture(self):
        fields=['S']+['0']*23;fields[11]='17';fields[12]='5';fields[19]='12345'
        return ('42 (name ) with spaces) '+' '.join(fields),
            'Name:\tfixture\nVmRSS:\t100 kB\nVmHWM:\t250 kB\n',
            'rchar: 1000\nwchar: 2000\nsyscr: 10\nsyscw: 20\nread_bytes: 4096\nwrite_bytes: 8192\ncancelled_write_bytes: -4096\n')

    def test_exact_kernel_units_and_identity_with_parentheses_in_comm(self):
        stat,status,io=self.fixture()
        result=_parse_linux_metrics(stat,status,io,pid=42,start_ticks='12345',ticks_per_second=100)
        self.assertEqual((result['cpu_user_seconds'],result['cpu_system_seconds']),(.17,.05))
        self.assertEqual(result['peak_rss_bytes'],250*1024)
        self.assertEqual(result['io']['write_bytes'],8192)
        self.assertEqual(result['io']['cancelled_write_bytes'],-4096)

    def test_missing_units_or_identity_never_become_zero_metrics(self):
        stat,status,io=self.fixture()
        for kwargs in (dict(pid=43,start_ticks='12345'),dict(pid=42,start_ticks='12346')):
            with self.assertRaises(ValueError):_parse_linux_metrics(stat,status,io,ticks_per_second=100,**kwargs)
        for bad in (status.replace(' kB',' bytes'),status.replace('VmHWM','unknown'),status+'VmHWM: 500 kB\n'):
            with self.assertRaises(ValueError):_parse_linux_metrics(stat,bad,io,pid=42,start_ticks='12345',ticks_per_second=100)

    def test_missing_io_and_negative_required_counters_are_rejected(self):
        stat,status,io=self.fixture()
        for bad in (io.replace('read_bytes','unknown'),io.replace('wchar: 2000','wchar: -1'),io+'rchar: 1\n'):
            with self.assertRaises(ValueError):_parse_linux_metrics(stat,status,bad,pid=42,start_ticks='12345',ticks_per_second=100)
