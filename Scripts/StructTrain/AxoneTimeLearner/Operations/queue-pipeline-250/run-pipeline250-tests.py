"""31 policy/CLI/sharing/handle checks; none is scientific evidence."""
import ctypes,importlib.util,json,os,socket,subprocess,sys,unittest
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');SOURCE=CTL/'queue-pipeline250-source-qualification-02/source';SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
sys.path[:0]=[str(SOURCE),str(SDK)]
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
class ExactHandle(unittest.TestCase):
    def test_exact_metadata_child_suspends_resumes_and_closes(self):
        api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True);ntdll=ctypes.WinDLL('ntdll',use_last_error=True)
        open_process=kernel.OpenProcess;open_process.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD];open_process.restype=api.W.HANDLE
        suspend=ntdll.NtSuspendProcess;suspend.argtypes=[api.W.HANDLE];suspend.restype=ctypes.c_long
        resume=ntdll.NtResumeProcess;resume.argtypes=[api.W.HANDLE];resume.restype=ctypes.c_long
        startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
        child=subprocess.Popen([sys.executable,'-I','-S','-B','-c','import time;time.sleep(30)'],creationflags=subprocess.CREATE_NEW_CONSOLE,startupinfo=startup)
        handle=open_process(0x101801,False,child.pid);self.assertTrue(handle);suspended=False
        try:
            identity=api.identity(handle);self.assertTrue(os.path.samefile(identity['executable'],sys.executable))
            self.assertEqual(suspend(handle),0);suspended=True;self.assertEqual(api.identity(handle),identity)
            script='$ProgressPreference="SilentlyContinue";@(Get-CimInstance Win32_Process -Filter "ParentProcessId='+str(child.pid)+'"|Select-Object ProcessId,ParentProcessId,Name)|ConvertTo-Json -Compress'
            result=subprocess.run(['powershell.exe','-NoProfile','-Command',script],capture_output=True,creationflags=0x08000000);self.assertEqual(result.returncode,0)
            values=json.loads(result.stdout or b'[]');values=[values]if type(values)is dict else values;self.assertEqual(len(values),1)
            self.assertEqual(values[0]['Name'].lower(),'conhost.exe');console=open_process(0x101000,False,values[0]['ProcessId']);self.assertTrue(console)
            try:
                self.assertTrue(os.path.samefile(api.identity(console)['executable'],Path(os.environ['SystemRoot'])/'System32/conhost.exe'))
                self.assertEqual(resume(handle),0);suspended=False;self.assertEqual(api.identity(handle),identity)
                api.check(api.terminate_process(handle,0));self.assertEqual(api.wait(handle,10000),0);self.assertEqual(child.wait(timeout=10),0)
                self.assertEqual(api.wait(console,10000),0)
            finally:api.close(console)
        finally:
            if suspended:resume(handle)
            if child.poll()is None:api.terminate_process(handle,9002);child.wait(timeout=10)
            api.close(handle)
suite=unittest.defaultTestLoader.loadTestsFromNames(['test_peer_main_pipeline_queue','test_queue_authority_recovery'])
suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(ExactHandle));assert suite.countTestCases()==30
result=unittest.TextTestRunner(verbosity=2).run(suite)
state=dict(kind='axone_pipeline_queue_policy_source_tests',policy_sharing_handle_tests_run=result.testsRun,
    failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),models_executed=False)
Path('tests.json').write_text(json.dumps(state,indent=2)+'\n');assert result.testsRun==30 and result.wasSuccessful()and not result.skipped
# The already qualified249 test uses the same protected, still absent target
# analysis name only before its launch. Here inspect the actual frozen help
# and our new pure constructor instead of calling that old output guard.
import peer_main_reader_contract as contract
data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');adapter=SDK/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py'
args=contract.arguments(data,data/'Seals/source-metadata-fixture/pointer.archive.json',adapter,data/'Experiments/source-metadata-fixture')
assert args[::2]==['--data-root','--gate-pointer','--archive-adapter','--archive-adapter-sha256','--output']and'--archive-id'not in args
help_result=subprocess.run([sys.executable,'-I','-S','-B',str(SDK/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15MainEvaluation.py'),'--help'],capture_output=True,timeout=60,creationflags=0x08000000)
assert help_result.returncode==0 and b'--archive-id'not in help_result.stdout and all(flag.encode()in help_result.stdout for flag in args[::2])
state.update(actual_frozen_CLI_help_checked=True,source_tests_passed=31,metadata_only_suspend_resume_exercised=True)
Path('tests.json').write_text(json.dumps(state,indent=2)+'\n')
