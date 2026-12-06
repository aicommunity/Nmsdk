"""32 policy/CLI/sharing/handle checks; none is scientific evidence."""
import ctypes,importlib.util,json,os,socket,subprocess,sys,unittest
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');SOURCE=CTL/'queue-pipeline250-source-qualification-03/source';SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
sys.path[:0]=[str(SOURCE),str(SDK)]
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
class ExactHandle(unittest.TestCase):
    def test_exact_metadata_child_suspends_resumes_and_closes(self):
        api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True);ntdll=ctypes.WinDLL('ntdll',use_last_error=True)
        open_process=kernel.OpenProcess;open_process.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD];open_process.restype=api.W.HANDLE
        suspend=ntdll.NtSuspendProcess;suspend.argtypes=[api.W.HANDLE];suspend.restype=ctypes.c_long
        resume=ntdll.NtResumeProcess;resume.argtypes=[api.W.HANDLE];resume.restype=ctypes.c_long
        child=subprocess.Popen([sys.executable,'-I','-S','-B','-c','import time;time.sleep(30)'],creationflags=0x08000000)
        handle=open_process(0x101801,False,child.pid);self.assertTrue(handle);suspended=False
        try:
            identity=api.identity(handle);self.assertTrue(os.path.samefile(identity['executable'],sys.executable))
            self.assertEqual(suspend(handle),0);suspended=True;self.assertEqual(api.identity(handle),identity)
            self.assertEqual(resume(handle),0);suspended=False;self.assertEqual(api.identity(handle),identity)
            api.check(api.terminate_process(handle,0));self.assertEqual(api.wait(handle,10000),0);self.assertEqual(child.wait(timeout=10),0)
        finally:
            if suspended:resume(handle)
            if child.poll()is None:api.terminate_process(handle,9002);child.wait(timeout=10)
            api.close(handle)
    def test_two_actual_console_hosts_have_exact_readonly_handles(self):
        api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        open_process=kernel.OpenProcess;open_process.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD];open_process.restype=api.W.HANDLE
        for pid,parent,creation in [(17220,14896,1796521034570),(17116,5264,1796503635791)]:
            script='$ProgressPreference="SilentlyContinue";Get-CimInstance Win32_Process -Filter "ProcessId='+str(pid)+'"|Select-Object ProcessId,ParentProcessId,Name|ConvertTo-Json -Compress'
            done=subprocess.run(['powershell.exe','-NoProfile','-Command',script],capture_output=True,creationflags=0x08000000);self.assertEqual(done.returncode,0)
            value=json.loads(done.stdout);self.assertEqual(value['ParentProcessId'],parent);self.assertEqual(value['Name'].lower(),'conhost.exe')
            handle=open_process(0x101000,False,pid);self.assertTrue(handle)
            try:
                identity=api.identity(handle);self.assertEqual(int(identity['creation_filetime'])//10000-11644473600000,creation)
                self.assertTrue(os.path.samefile(identity['executable'],Path(os.environ['SystemRoot'])/'System32/conhost.exe'))
            finally:api.close(handle)
suite=unittest.defaultTestLoader.loadTestsFromNames(['test_peer_main_pipeline_queue','test_queue_authority_recovery'])
suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(ExactHandle));assert suite.countTestCases()==31
result=unittest.TextTestRunner(verbosity=2).run(suite)
state=dict(kind='axone_pipeline_queue_policy_source_tests',policy_sharing_handle_tests_run=result.testsRun,
    failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),models_executed=False)
Path('tests.json').write_text(json.dumps(state,indent=2)+'\n');assert result.testsRun==31 and result.wasSuccessful()and not result.skipped
# The already qualified249 test uses the same protected, still absent target
# analysis name only before its launch. Here inspect the actual frozen help
# and our new pure constructor instead of calling that old output guard.
import peer_main_reader_contract as contract
data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');adapter=SDK/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py'
args=contract.arguments(data,data/'Seals/source-metadata-fixture/pointer.archive.json',adapter,data/'Experiments/source-metadata-fixture')
assert args[::2]==['--data-root','--gate-pointer','--archive-adapter','--archive-adapter-sha256','--output']and'--archive-id'not in args
help_result=subprocess.run([sys.executable,'-I','-S','-B',str(SDK/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15MainEvaluation.py'),'--help'],capture_output=True,timeout=60,creationflags=0x08000000)
assert help_result.returncode==0 and b'--archive-id'not in help_result.stdout and all(flag.encode()in help_result.stdout for flag in args[::2])
state.update(actual_frozen_CLI_help_checked=True,source_tests_passed=32,metadata_only_suspend_resume_exercised=True,actual_two_console_hosts_readonly_checked=True)
Path('tests.json').write_text(json.dumps(state,indent=2)+'\n')
