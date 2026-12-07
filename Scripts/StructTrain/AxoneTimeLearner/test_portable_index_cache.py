"""Actual Git stat-cache changes, with byte-level scope checks; no neural data."""
import copy
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import unittest
import portable_index_cache as cache
import portable_parallel_inventory as parallel


class IndexCache(unittest.TestCase):
    def setUp(self):
        self.fixtures=Path(os.environ['AXONE_PORTABLE_FIXTURE_ROOT']).resolve(strict=True)
        self.root=Path(tempfile.mkdtemp(prefix='index-cache-',dir=self.fixtures))
        self.addCleanup(self.cleanup);self.git=os.environ['AXONE_STAGE_GIT'];self.closure={}
        for name in ('root','Module'):
            repo=self.root if name=='root' else self.root/name;repo.mkdir(exist_ok=True)
            self.command(repo,'init','--initial-branch=axone_fixture')
            self.command(repo,'config','core.autocrlf','false')
            (repo/'.gitattributes').write_bytes(b'* -text\n');(repo/'source.txt').write_bytes(b'actual fixture bytes\n')
            self.command(repo,'add','.gitattributes','source.txt')
            self.command(repo,'-c','user.name=AxoneFixture','-c','user.email=fixture@example.invalid',
                '-c','commit.gpgsign=false','commit','-m','Fixture')
            self.closure[name]=dict(head=self.command(repo,'rev-parse','HEAD').decode().strip(),status='')
            os.utime(repo/'source.txt',ns=(1200000000000000000,1200000000000000000))
        self.before=parallel.inventory(self.root)
    def command(self,repo,*args):
        return subprocess.check_output([self.git,'--no-optional-locks','-c','gc.auto=0','-c','maintenance.auto=false',
            '-c','core.fsmonitor=false','-C',str(repo),*args],stderr=subprocess.PIPE,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    def cleanup(self):
        self.assertEqual(self.root.resolve().parent,self.fixtures)
        self.assertTrue(self.root.name.startswith('index-cache-'))
        def readonly(function,path,error):
            if not isinstance(error,PermissionError):raise error
            os.chmod(path,stat.S_IREAD|stat.S_IWRITE);function(path)
        shutil.rmtree(parallel.io_path(self.root),onexc=readonly)
    def refresh(self,inventory=parallel.inventory,closure=None):
        return cache.refresh(self.root,self.closure if closure is None else closure,self.before,
            git_program=self.git,inventory=inventory)
    def test_only_indexes_change_and_all_working_bytes_stay_exact(self):
        proof,after=self.refresh()
        self.assertTrue(proof['only_private_index_bytes_changed'])
        self.assertEqual(len(proof['repositories']),2)
        self.assertTrue(proof['changed_indexes'])
        self.assertLessEqual(set(proof['changed_indexes']),{'.git/index','Module/.git/index'})
        self.assertEqual({k:v for k,v in after.items() if '.git' not in k.split('/')},
            {k:v for k,v in self.before.items() if '.git' not in k.split('/')})
    def test_a_config_edit_cannot_hide_as_an_index_refresh(self):
        def changed_inventory(root):
            with (root/'.git/config').open('ab') as stream:stream.write(b'\n# forbidden metadata edit\n')
            return parallel.inventory(root)
        with self.assertRaisesRegex(ValueError,'non_index_bytes_changed'):self.refresh(changed_inventory)
    def test_an_extra_file_is_rejected(self):
        def changed_inventory(root):
            (root/'extra').write_bytes(b'not transported');return parallel.inventory(root)
        with self.assertRaisesRegex(ValueError,'namespace_changed'):self.refresh(changed_inventory)
    def test_a_changed_working_file_is_rejected(self):
        def changed_inventory(root):
            (root/'source.txt').write_bytes(b'changed working bytes');return parallel.inventory(root)
        with self.assertRaisesRegex(ValueError,'non_index_bytes_changed'):self.refresh(changed_inventory)
    def test_foreign_repository_path_is_rejected(self):
        closure=copy.deepcopy(self.closure);closure['../foreign']=closure.pop('Module')
        with self.assertRaisesRegex(ValueError,'repository_path'):self.refresh(closure=closure)
    def test_a_different_head_is_rejected(self):
        closure=copy.deepcopy(self.closure);closure['Module']['head']='0'*40
        with self.assertRaisesRegex(ValueError,'head_before'):self.refresh(closure=closure)
    def test_real_sparse_flags_and_absent_working_files_are_preserved(self):
        for directory in ('included','excluded'):
            path=self.root/directory;path.mkdir();(path/'source.txt').write_bytes(directory.encode())
        self.command(self.root,'add','included/source.txt','excluded/source.txt')
        self.command(self.root,'-c','user.name=AxoneFixture','-c','user.email=fixture@example.invalid',
            '-c','commit.gpgsign=false','commit','-m','Sparse fixture')
        self.command(self.root,'sparse-checkout','init','--cone','--sparse-index')
        self.command(self.root,'sparse-checkout','set','included')
        self.assertFalse((self.root/'excluded/source.txt').exists())
        flags=self.command(self.root,'ls-files','-v','-z')
        self.assertTrue(any(row.startswith(b'S ') for row in flags.split(b'\0')))
        self.closure['root']['head']=self.command(self.root,'rev-parse','HEAD').decode().strip()
        self.before=parallel.inventory(self.root)
        proof,after=self.refresh()
        self.assertEqual(self.command(self.root,'ls-files','-v','-z'),flags)
        self.assertFalse((self.root/'excluded/source.txt').exists())
        self.assertEqual(set(after),set(self.before));self.assertTrue(proof['only_private_index_bytes_changed'])


if __name__=='__main__':unittest.main()
