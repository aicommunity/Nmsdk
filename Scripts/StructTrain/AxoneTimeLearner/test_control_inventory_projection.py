"""Exercise the two real metadata schemas and real captured AQ admissions."""
import copy,json,os,sys,unittest
from pathlib import Path
sys.dont_write_bytecode=True;sys.path[:0]=[str(Path(__file__).resolve().parent),r'C:\Projects\nmsdk-axone-sdks\b80d969b']
import qualified_axone_runtime as q
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');CTL=Path(r'C:\Projects\nmsdk-axone-control')
class ActualInventoryProjection(unittest.TestCase):
    def test_real_native_size_and_bytes_records_have_same_content(self):
        aq=q.read(DATA/'NativeChecks/engineering-host33-b80d969b-01/runtime-files-before.json')
        peer=q.read(DATA/'NativeChecks/main-evaluation-admission-host-b80d969b-n14-01/runtime-files-before.json')
        self.assertTrue(all('size'in r for r in aq.values()));self.assertTrue(all('bytes'in r for r in peer.values()))
        self.assertEqual(q.inventory_values(aq),q.inventory_values(peer))
    def test_ambiguous_size_cannot_be_accepted(self):
        with self.assertRaises(ValueError):q.inventory_values({'fixture':dict(bytes=1,size=2,sha256='a'*64)})
    def test_boolean_size_is_not_an_integer_record(self):
        with self.assertRaises(ValueError):q.inventory_values({'fixture':dict(bytes=True,sha256='a'*64)})
    def test_changed_hash_is_not_normalized_away(self):
        rows=q.read(DATA/'NativeChecks/engineering-host33-b80d969b-01/runtime-files-before.json');other=copy.deepcopy(rows)
        first=next(iter(other));other[first]['sha256']='0'*64;self.assertNotEqual(q.inventory_values(rows),q.inventory_values(other))
    def load(self,profile):
        path=DATA/'Seals'/q.metadata_label(profile,'AQUA3060')/'pointer.archive.json'
        return q.load(profile,'AQUA3060',DATA,dict(archive_relative=path.relative_to(DATA).as_posix(),**q.record(path)))
    def test_real_cpp33_can_be_read_without_modifying_snapshots(self):
        self.assertEqual(self.load('main_peers')['root'],q.PROFILES['main_peers']['root'])
    def test_real_cpp51_can_be_read_without_modifying_snapshots(self):
        self.assertEqual(self.load('retained_main')['root'],q.PROFILES['retained_main']['root'])
    def test_real_cpp33_private_copy_retains_fingerprint(self):
        SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');sys.path.insert(0,str(SDK))
        context=self.load('main_peers');destination=Path(os.environ['AXONE_CONTROL_COPY_PROOF_ROOT'])/'runtime-copy-b80'
        self.assertTrue(destination.resolve().is_relative_to(CTL))
        git=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
        manifest=q.copy_runtime(context,destination,git);self.assertEqual(manifest['runtime_fingerprint'],context['runtime']['runtime_fingerprint'])
    def test_both_original_before_after_snapshots_unchanged(self):
        for label in ('engineering-host33-b80d969b-01','engineering-retained51-63e99adf-01'):
            path=DATA/'NativeChecks'/label
            self.assertEqual((path/'runtime-files-before.json').read_bytes(),(path/'runtime-files-after.json').read_bytes())

if __name__=='__main__':unittest.main()
