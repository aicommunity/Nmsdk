"""Actual Git sparse-index fixtures; none contain neural data or model calls."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import portable_git_scope as scope


class SparseScope(unittest.TestCase):
    def setUp(self):
        self.git=os.environ['AXONE_SCOPE_GIT'];base=Path(os.environ['AXONE_SCOPE_FIXTURES']).resolve(strict=True)
        self.temporary=tempfile.TemporaryDirectory(dir=base)
        self.root=Path(self.temporary.name).resolve();self.assertTrue(self.root.is_relative_to(base))
        self.addCleanup(self.temporary.cleanup)
        self.source=self.root/'source';self.source.mkdir();self.target=self.root/'target'
        self.run_git(self.source,'init','--initial-branch=scope_fixture')
        self.run_git(self.source,'config','core.autocrlf','false')
        for name,value in (('root.txt','root fixture\n'),('keep/present.txt','present fixture\n'),('omit/absent.txt','absent fixture\n')):
            path=self.source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(value.encode())
        self.run_git(self.source,'add','.')
        self.run_git(self.source,'-c','user.name=AX scope fixture','-c','user.email=scope-fixture@example.invalid','commit','-m','metadata fixture')
        self.run_git(self.source,'sparse-checkout','init','--cone','--sparse-index')
        self.run_git(self.source,'sparse-checkout','set','keep')
        self.target.mkdir();self.run_git(self.target,'init','--initial-branch=scope_fixture')
        self.run_git(self.target,'fetch','--no-recurse-submodules',str(self.source),'HEAD')
        head=self.run_git(self.source,'rev-parse','HEAD').decode().strip()
        self.run_git(self.target,'update-ref','HEAD',head);self.run_git(self.target,'read-tree',head)
        for name in ('root.txt','keep/present.txt'):
            path=self.target/name;path.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(self.source/name,path)

    def run_git(self,repo,*args):
        try:
            return subprocess.check_output([self.git,'-c','core.hooksPath='+str(self.root/'no-hooks'),'-C',str(repo),
                '--git-dir='+str(repo/'.git'),'--work-tree='+str(repo),*args],stderr=subprocess.PIPE,
                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        except subprocess.CalledProcessError as error:
            raise RuntimeError(dict(stderr_text=error.stderr.decode('utf-8',errors='replace'),stderr_hex=error.stderr.hex())) from error

    def test_exact_original_sparse_flags_and_working_bytes_are_preserved(self):
        self.assertIn(b'omit/absent.txt',self.run_git(self.target,'status','--porcelain','--untracked-files=no'))
        before={name:(self.target/name).read_bytes() for name in ('root.txt','keep/present.txt')}
        proof=scope.restore_sparse_scope(self.source,self.target,self.root/'backup',git_program=self.git)
        self.assertTrue(proof['exact_source_index_flags_verified']);self.assertFalse(proof['working_files_written'])
        self.assertFalse((self.target/'omit/absent.txt').exists())
        self.assertEqual(self.run_git(self.target,'status','--porcelain','--untracked-files=no'),b'')
        self.assertEqual(before,{name:(self.target/name).read_bytes() for name in before})

    def test_original_and_target_alias_are_rejected_before_backup(self):
        with self.assertRaises(AssertionError):scope.restore_sparse_scope(self.source,self.source,self.root/'backup',git_program=self.git)
        self.assertFalse((self.root/'backup').exists())

    def test_dirty_original_is_rejected_without_target_metadata_changes(self):
        before=scope.record(self.target/'.git/config');(self.source/'keep/present.txt').write_bytes(b'changed\n')
        with self.assertRaisesRegex(AssertionError,'dirty_original_scope'):
            scope.restore_sparse_scope(self.source,self.target,self.root/'backup',git_program=self.git)
        self.assertFalse((self.root/'backup').exists());self.assertEqual(scope.record(self.target/'.git/config'),before)

    def test_existing_backup_cannot_be_overwritten(self):
        backup=self.root/'backup';backup.mkdir();(backup/'retain').write_bytes(b'unchanged')
        with self.assertRaises(AssertionError):scope.restore_sparse_scope(self.source,self.target,backup,git_program=self.git)
        self.assertEqual((backup/'retain').read_bytes(),b'unchanged')
