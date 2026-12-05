"""Old real CPP25 may never stand in for the new CPP33/CPP51 admission."""
import socket,sys,unittest
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import qualified_axone_runtime as q
class QualifiedRuntimeScope(unittest.TestCase):
    def test_exact_main_authority_label(self):self.assertEqual(q.metadata_label('main_peers','AQUA3060'),'engineering-host33-b80d969b-01')
    def test_retained_not_admitted_on_peer(self):
        with self.assertRaises(ValueError):q.metadata_label('retained_main','MINIPC')
    def test_unknown_profile(self):
        with self.assertRaises(ValueError):q.metadata_label('arbitrary','AQUA3060')
    def test_parent_escape(self):
        with self.assertRaises(ValueError):q.member(Path('C:/Projects'),'../Windows')
    def test_drive_escape(self):
        with self.assertRaises(ValueError):q.member(Path('C:/Projects'),'C:/Windows')
    def test_real_old_cpp25_cannot_admit_new_binary(self):
        assert socket.gethostname().upper()=='AQUA3060'
        data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');relative='Seals/main-evaluation-admission-full-0af2f8e0-01/pointer.archive.json'
        r=dict(archive_relative=relative,**q.record(data/relative))
        with self.assertRaisesRegex(ValueError,'exact_admission_pointer'):q.load('main_peers','AQUA3060',data,r)
if __name__=='__main__':unittest.main()
