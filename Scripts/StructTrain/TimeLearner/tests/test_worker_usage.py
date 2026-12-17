import concurrent.futures
import subprocess
import sys
import unittest

from .. import worker_usage as usage


class WorkerTests(unittest.TestCase):
    def test_run_ids(self):
        self.assertNotEqual(usage.run_id("development/a"), usage.run_id("development/a"))

    @unittest.skipUnless(sys.platform == "linux", "Linux wait4")
    def test_separate_children(self):
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            jobs = [pool.submit(usage.measured, [sys.executable, "-c", "pass"],
                                timeout=10) for _ in range(2)]
        a, b = [job.result() for job in jobs]
        self.assertNotEqual(a["pid"], b["pid"])
        for item in (a, b):
            self.assertGreater(item["peak_kib"], 0)
            self.assertGreater(item["user_s"]+item["system_s"], 0)
        with self.assertRaises(subprocess.CalledProcessError):
            usage.measured([sys.executable, "-c", "raise SystemExit(1)"], timeout=10)
        with self.assertRaises(subprocess.TimeoutExpired):
            usage.measured([sys.executable, "-c", "import time; time.sleep(2)"], timeout=.1)
