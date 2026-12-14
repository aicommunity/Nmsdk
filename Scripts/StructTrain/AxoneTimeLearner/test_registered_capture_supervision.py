"""Actual server qualification inputs; no native models and no mocked acceptance."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import unittest

sys.path.insert(0,str(Path(__file__).parent))
import registered_capture_supervision as r


class RegisteredCaptureSupervision(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        cls.profile_path=Path(os.environ['AXONE_REGISTERED_SUPERVISION_TEST_PROFILE']).resolve(strict=True)
        cls.profile=r.read(cls.profile_path);cls.source=Path(cls.profile['compiled_source_root'])
        cls.data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
        cls.protocol=cls.source/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P4-main-axone-training-v3.json'
        cls.outputs=cls.profile_path.parent/'negative-profile-tests'
        if cls.outputs.exists():raise RuntimeError('fresh_test_output_required')
        cls.outputs.mkdir()
        sys.path.insert(0,str(cls.source))
        spec=importlib.util.spec_from_file_location('registered_supervision_test_seal',Path(__file__).parent/'Seal-Server15Attempt.py')
        cls.seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.seal)

    def admitted(self,path,selected=None):
        return r.admit(path,source=self.source,protocol=self.protocol,
            selected_test_id=selected or self.profile['allowed_test_ids'][0],data=self.data,seal=self.seal)

    def rejected(self,key,value,reason):
        profile=copy.deepcopy(self.profile);profile[key]=value
        path=self.outputs/(self._testMethodName+'.json');path.write_text(json.dumps(profile)+'\n')
        with self.assertRaisesRegex(RuntimeError,reason):self.admitted(path)

    def test_real_qualification_and_unique_namespace_preserve_the_sdk(self):
        from Scripts.StructTrain.TimeLearner import windows_process as original
        before=r.record(original.__file__)
        self.assertEqual(Path(original.__file__).resolve(),self.source/'Scripts/StructTrain/TimeLearner/windows_process.py')
        context=self.admitted(self.profile_path)
        self.assertIsNot(context.backend,original)
        self.assertEqual(r.record(context.backend.__file__)['sha256'],r.BACKEND)
        self.assertEqual(r.record(original.__file__),before)
        self.assertEqual(context.run_native_gate.__module__,r.PACKAGE+'.Scripts.StructTrain.TimeLearner.native_gate')
        self.assertFalse(context.registration['standard_scripts_namespace_replaced'])
        context.recheck()

    def test_wrong_backend_is_refused(self):
        self.rejected('backend_sha256','0'*64,'profile_identity')

    def test_isolated_gate_imports_the_profile_before_refusing_a_nonexecutable_recipe(self):
        # Exercise the actual -I -S -B startup path. The deliberately disabled
        # recipe makes C++ execution impossible and does not acquire a claim.
        protocol=self.outputs/'disabled-protocol.json';value=r.read(self.protocol)
        value['runtime_execution_allowed']=False;protocol.write_text(json.dumps(value)+'\n')
        output=self.data/'Reviews'/('registered-supervision-isolated-startup-'+self.profile['actor_root_commit'][:8])
        self.assertFalse(output.exists())
        args=[sys.executable,'-I','-S','-B',str(Path(__file__).parent/'Run-Server15NativeGate.py'),
            '--source-root',str(self.source),'--runtime',str(self.data/'Runtime/11b4de07-execution-01'),
            '--cache',r'C:\Projects\nmsdk-axone-builds\11b4de07-release-01\CMakeCache.txt',
            '--protocol',str(protocol),'--data-root',str(self.data),'--output',str(output),
            '--archive-id','7d37d9df-beda-4bdd-9cc2-7068e364f154','--expected-root-commit',r.COMPILED,
            '--case-id',self.profile['allowed_test_ids'][0],'--registered-supervision-profile',str(self.profile_path)]
        child=subprocess.run(args,capture_output=True,text=True,timeout=120,creationflags=0x08000000)
        self.assertEqual(child.returncode,1,child.stderr)
        result=r.read(output/'result.json');self.assertEqual(result['error'],'source_declaration_is_not_executable')
        self.assertTrue((output/'registered-supervision-admission-before.json').is_file())
        self.assertFalse((output/'native-gate').exists())

    def test_different_compiled_root_is_refused(self):
        self.rejected('compiled_root_commit','2afbe2145151b9f11f9a93649ec1d3a34cb1ae77','profile_identity')

    def test_primary_training_retry_is_refused(self):
        self.rejected('primary_training_retry_authorized',True,'profile_identity')

    def test_other_supervision_root_is_refused(self):
        self.rejected('supervision_root_commit','0'*40,'profile_identity')

    def test_duplicate_condition_inventory_is_refused(self):
        ids=self.profile['allowed_test_ids'];self.rejected('allowed_test_ids',[ids[0],*ids[:-1]],'only_seventy')

    def test_an_existing_condition_cannot_use_the_new_profile(self):
        with self.assertRaisesRegex(RuntimeError,'only_seventy'):
            self.admitted(self.profile_path,'P4Main/AxoneMainStudy.TrainAndExportDeclaredCondition/axone_span25_c25pf_ns_canonical_b128')

    def test_nonunique_export_namespace_is_refused(self):
        self.rejected('source_export',str(self.profile_path.parent),'export_scope')


if __name__=='__main__':unittest.main()
