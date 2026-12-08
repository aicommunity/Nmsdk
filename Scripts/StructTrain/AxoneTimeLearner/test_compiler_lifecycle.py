"""Failure-boundary and saved-profile fixtures; never execute a compiler."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import native_test_extension as extension
import owned_compiler_auxiliaries as auxiliary


class CompilerLifecycle(unittest.TestCase):
    def test_01_operation_error_drains_children_before_propagating(self):
        calls=[]
        with tempfile.TemporaryDirectory() as temporary,patch.object(auxiliary,'wait_nonconsole_auxiliaries',side_effect=lambda **kw:(calls.append('drained') or {'all_nonconsole_auxiliaries_closed_naturally':True})):
            with self.assertRaisesRegex(ValueError,'original compile error'):
                with auxiliary.compiler_auxiliary_scope(temporary,7):raise ValueError('original compile error')
            self.assertEqual(calls,['drained'])
            value=json.loads((Path(temporary)/'compiler-auxiliary-lifecycle.json').read_bytes())
            self.assertFalse(value['operation_completed']);self.assertEqual(value['operation_error']['type'],'ValueError')
            self.assertTrue(value['observation']['all_nonconsole_auxiliaries_closed_naturally'])

    def test_02_success_still_requires_whole_job_natural_closure(self):
        with tempfile.TemporaryDirectory() as temporary,patch.object(auxiliary,'wait_nonconsole_auxiliaries',return_value={'closed':True}) as wait:
            with auxiliary.compiler_auxiliary_scope(temporary,11) as result:pass
            wait.assert_called_once_with(timeout_seconds=11,observation_path=Path(temporary)/'compiler-auxiliary-timeout.json')
            self.assertTrue(result['operation_completed']);self.assertTrue(result['entire_job_closure_still_required'])
            self.assertFalse(result['processes_terminated_by_this_scope'])

    def test_03_observer_error_preserves_both_errors_in_the_ledger(self):
        with tempfile.TemporaryDirectory() as temporary,patch.object(auxiliary,'wait_nonconsole_auxiliaries',side_effect=RuntimeError('observer error')):
            with self.assertRaisesRegex(RuntimeError,'observer error'):
                with auxiliary.compiler_auxiliary_scope(temporary):raise ValueError('link error')
            value=json.loads((Path(temporary)/'compiler-auxiliary-lifecycle.json').read_bytes())
            self.assertEqual(value['operation_error']['message'],'link error')
            self.assertEqual(value['observation_error']['message'],'observer error')

    def profile(self,root,**changes):
        compiler=root/'tools/bin/Hostx64/x64/cl.exe';compiler.parent.mkdir(parents=True);compiler.write_bytes(b'fixture only, never executable')
        variables=dict(PATH='fixture path',INCLUDE='fixture include',LIB='fixture lib',VCTOOLSINSTALLDIR=str(root/'tools'),
            VCTOOLSVERSION='14.40.33807',VSCMD_ARG_TGT_ARCH='x64')
        variables.update(changes);path=root/'profile.json'
        path.write_text(json.dumps(dict(kind='axone_compiler_environment_paths',variables=variables)),encoding='utf-8')
        output=root/'output';output.mkdir()
        return dict(path=str(path),**extension.record(path)),compiler,output

    def test_04_profile_reuse_does_not_invoke_a_shell_or_dump_the_environment(self):
        with tempfile.TemporaryDirectory() as temporary,patch.object(extension.subprocess,'run',side_effect=AssertionError('shell forbidden')):
            reference,compiler,output=self.profile(Path(temporary))
            result=extension.saved_compiler_environment(reference,compiler,output)
            value=json.loads((output/'compiler-environment.json').read_bytes())
            self.assertEqual(result['VSCMD_ARG_TGT_ARCH'],'x64');self.assertFalse(value['environment_bootstrap_executed'])
            self.assertFalse(value['complete_environment_dump']);self.assertEqual(value['reused_profile'],reference)

    def test_05_changed_profile_hash_refuses_before_reuse(self):
        with tempfile.TemporaryDirectory() as temporary:
            reference,compiler,output=self.profile(Path(temporary));reference['sha256']='0'*64
            with self.assertRaisesRegex(AssertionError,'saved_compiler_profile_bytes'):extension.saved_compiler_environment(reference,compiler,output)
            self.assertFalse((output/'compiler-environment.json').exists())

    def test_06_profile_options_and_unknown_variables_are_rejected(self):
        for key in ('CL','_CL_','LINK','SECRET'):
            with self.subTest(key=key),tempfile.TemporaryDirectory() as temporary:
                reference,compiler,output=self.profile(Path(temporary),**{key:'not allowed'})
                with self.assertRaisesRegex(AssertionError,'saved_compiler_profile_variables'):extension.saved_compiler_environment(reference,compiler,output)

    def test_07_different_compiler_or_architecture_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            reference,compiler,output=self.profile(Path(temporary));other=Path(temporary)/'other.exe';other.write_bytes(b'other fixture')
            with self.assertRaisesRegex(AssertionError,'saved_compiler_identity'):extension.saved_compiler_environment(reference,other,output)
        with tempfile.TemporaryDirectory() as temporary:
            reference,compiler,output=self.profile(Path(temporary),VSCMD_ARG_TGT_ARCH='x86')
            with self.assertRaisesRegex(AssertionError,'saved_compiler_architecture'):extension.saved_compiler_environment(reference,compiler,output)

    def test_08_inherited_injected_options_are_removed(self):
        with tempfile.TemporaryDirectory() as temporary,patch.dict(os.environ,{'CL':'bad','_CL_':'bad','LINK':'bad'}):
            reference,compiler,output=self.profile(Path(temporary));result=extension.saved_compiler_environment(reference,compiler,output)
            self.assertTrue(all(key not in result for key in ('CL','_CL_','LINK')))


if __name__=='__main__':unittest.main()
