"""Eight checks of the real frozen CLI and the actual unanalysed group."""
import importlib.util,json,os,socket,subprocess,sys,unittest
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');SOURCE=CTL/'reader-cli249-source-qualification-01/source';SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
sys.path[:0]=[str(SOURCE),str(SDK)];spec=importlib.util.spec_from_file_location('recovered249',SOURCE/'Finalize-Server15PeerMainGroupRecovered.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');ADAPTER=SDK/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py'
POINTER=DATA/'Seals/peer-main-b80d969b-010-01/pointer.archive.json';OUTPUT=DATA/'Experiments/peer-main-b80d969b-010-01-analysis-recovery249-01'
OLD=CTL/'qualified-science235-g01-finalizer-01/result.json'
class Contract(unittest.TestCase):
    def test_01_exact_five_options(self):self.assertEqual(m.reader_arguments(DATA,POINTER,ADAPTER,OUTPUT)[::2],['--data-root','--gate-pointer','--archive-adapter','--archive-adapter-sha256','--output'])
    def test_02_unsupported_archive_id_is_absent(self):self.assertNotIn('--archive-id',m.reader_arguments(DATA,POINTER,ADAPTER,OUTPUT))
    def test_03_real_frozen_adapter_digest_is_bound(self):self.assertEqual(m.reader_arguments(DATA,POINTER,ADAPTER,OUTPUT)[7],m.q.sha(ADAPTER))
    def test_04_original_pointer_is_used(self):self.assertEqual(m.reader_arguments(DATA,POINTER,ADAPTER,OUTPUT)[3],str(POINTER))
    def test_05_new_output_cannot_overwrite_original_failure(self):
        self.assertEqual(m.reader_arguments(DATA,POINTER,ADAPTER,OUTPUT)[-1],str(OUTPUT));self.assertFalse(OUTPUT.exists())
    def test_06_actual_frozen_help_has_the_same_five_options(self):
        result=subprocess.run([sys.executable,'-I','-S','-B',str(SDK/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15MainEvaluation.py'),'--help'],capture_output=True,timeout=60,creationflags=0x08000000)
        self.assertEqual(result.returncode,0,result.stderr.decode(errors='replace'));self.assertNotIn(b'--archive-id',result.stdout)
        for flag in m.reader_arguments(DATA,POINTER,ADAPTER,OUTPUT)[::2]:self.assertIn(flag.encode(),result.stdout)
    def test_07_ten_actual_native_and_transport_passes_are_preserved(self):
        value=m.failed_cli_predecessor(OLD);self.assertEqual(len(value['cases']),10)
    def test_08_original_failed_owner_is_unchanged(self):
        before=OLD.read_bytes();m.failed_cli_predecessor(OLD);self.assertEqual(OLD.read_bytes(),before)
suite=unittest.defaultTestLoader.loadTestsFromTestCase(Contract);result=unittest.TextTestRunner(verbosity=2).run(suite)
Path('tests.json').write_text(json.dumps(dict(kind='axone_peer_reader_frozen_CLI_contract_tests',tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),models_executed=False),indent=2)+'\n')
raise SystemExit(0 if result.testsRun==8 and result.wasSuccessful()and not result.skipped else 1)
