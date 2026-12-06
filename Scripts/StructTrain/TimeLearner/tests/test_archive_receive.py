import hashlib
import json
import os
from pathlib import Path
import tempfile
import threading
import time
import unittest

from Scripts.StructTrain.TimeLearner.archive_receive import receive
from Scripts.StructTrain.TimeLearner.external_archive import ARCHIVE_KIND, DEFAULT_ROOT, resolve
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations


@unittest.skipUnless(os.name=='posix','actual POSIX FIFO transport')
class ArchiveReceiveTests(unittest.TestCase):
    def fixture(self, root):
        primary=root/'archive'; primary.mkdir()
        (primary/'archive.root.json').write_text(json.dumps(dict(kind=ARCHIVE_KIND,schema_version=1,authoritative_root=DEFAULT_ROOT)))
        (primary/'objects/sha256').mkdir(parents=True)
        control=root/'control'; control.mkdir()
        reg=Reservations(root/'ledger.sqlite3',capacity=dict(slots=1,memory_bytes=1024**3,disk_bytes=1024**3))
        lease=reg.reserve('receive',[dict(path=str(control),access='write'),dict(path=str(primary),access='write')],ttl_seconds=60,demands=dict(slots=1,memory_bytes=1024,disk_bytes=1024**2))
        return primary,control,reg,lease

    def writer(self, control, raw):
        pipe=control/'stream.pipe'
        def run():
            limit=time.monotonic()+10
            while not pipe.exists():
                if time.monotonic()>limit:return
                time.sleep(.01)
            with pipe.open('wb',buffering=0)as stream:stream.write(raw)
        t=threading.Thread(target=run,daemon=True);t.start();return t

    def test_exact_stream_and_idempotent_object(self):
        with tempfile.TemporaryDirectory()as temporary:
            root=Path(temporary).resolve();primary,control,reg,lease=self.fixture(root)
            raw=b'time;value\r\n0;-0.0\r\n'*1000;expected=dict(sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw))
            t=self.writer(control,raw)
            try:
                result=receive(control,primary,expected,reg,lease['token'],source={'host':'fixture'},minimum_free_bytes=0)
                t.join(10);self.assertFalse(t.is_alive())
                self.assertEqual(resolve(result['reference'],primary).read_bytes(),raw)
                self.assertFalse((control/'incoming.bin').exists());self.assertFalse((control/'stream.pipe').exists())
                # Another control needs its own real write scope.
                second=root/'second';second.mkdir();reg.release(lease['token'],note='first closed')
                lease=reg.reserve('second',[dict(path=str(second),access='write'),dict(path=str(primary),access='write')],ttl_seconds=60,demands=dict(slots=1,memory_bytes=1024,disk_bytes=1024))
                again=receive(second,primary,expected,reg,lease['token'],source={'host':'fixture'},minimum_free_bytes=0)
                self.assertTrue(again['existing_object_verified']);self.assertEqual(again['transport_bytes'],0)
            finally:reg.release(lease['token'],note='fixture closed')

    def test_incorrect_or_truncated_input_never_published(self):
        for raw in [b'wrong',b'short']:
            with self.subTest(raw=raw),tempfile.TemporaryDirectory()as temporary:
                root=Path(temporary).resolve();primary,control,reg,lease=self.fixture(root)
                expected=dict(sha256=hashlib.sha256(b'right').hexdigest(),bytes=5 if raw==b'wrong'else 6)
                t=self.writer(control,raw)
                try:
                    with self.assertRaisesRegex(ValueError,'content_mismatch|premature_eof'):
                        receive(control,primary,expected,reg,lease['token'],source={'host':'fixture'},minimum_free_bytes=0)
                    t.join(10);self.assertFalse(t.is_alive())
                    self.assertFalse(list((primary/'objects/sha256').glob('*/*')))
                    self.assertTrue((control/'failure.json').exists())
                finally:reg.release(lease['token'],note='negative fixture closed')
