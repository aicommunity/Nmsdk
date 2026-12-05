"""Real Git integration: config publication preserves a dirty checkout/index."""
import os,subprocess,sys,tempfile,unittest
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import config_git_publication as c
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
SCOPE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/execution/peer-main-dispatch-v1/g01/'
class ActualGit(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='axone-private-index-');self.root=Path(self.tmp.name);self.repo=self.root/'repo';self.repo.mkdir()
        self.run_git('init');self.run_git('config','user.name','AX integration fixture');self.run_git('config','user.email','fixture@example.invalid')
        (self.repo/'retained.txt').write_bytes(b'Original\n');self.run_git('add','retained.txt');self.run_git('commit','-m','Initial integration fixture')
        self.parent=self.run_git('rev-parse','HEAD').strip();(self.repo/'retained.txt').write_bytes(b'Staged change\n');self.run_git('add','retained.txt');(self.repo/'retained.txt').write_bytes(b'Unstaged change\n')
        self.index=self.run_git('ls-files','--stage');self.head=self.parent;self.branch='refs/heads/work/axone_timelearner/235-main-peer-dispatch'
    def tearDown(self):
        assert self.root.resolve().is_relative_to(Path(tempfile.gettempdir()).resolve())and self.root.name.startswith('axone-private-index-')and not self.root.is_junction()
        self.tmp.cleanup()
    def run_git(self,*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(self.repo),*args],stderr=subprocess.PIPE,creationflags=0x08000000).decode()
    def publish(self,files,index='own.index',parent=None):return c.publish(GIT,self.repo,parent or self.parent,self.branch,files,self.root/index,'Declared execution configs')
    def test_exact_published_bytes_preserve_dirty_tree_staged_index_and_head(self):
        raw=b'{"attempt":"fixture","models_executed":false}\n';r=self.publish({SCOPE+'000.json':raw})
        self.assertEqual(self.run_git('show',r['bin_commit']+':'+SCOPE+'000.json').encode(),raw)
        self.assertEqual(self.run_git('rev-parse','HEAD').strip(),self.head);self.assertEqual(self.run_git('ls-files','--stage'),self.index)
        self.assertEqual((self.repo/'retained.txt').read_bytes(),b'Unstaged change\n');self.assertEqual(self.run_git('show',r['bin_commit']+':retained.txt'),'Original\n')
    def test_stale_parent_cannot_overwrite_a_published_branch(self):
        r=self.publish({SCOPE+'000.json':b'{}\n'})
        with self.assertRaisesRegex(ValueError,'branch_parent_changed'):self.publish({SCOPE+'001.json':b'{}\n'},'second.index')
        self.assertEqual(self.run_git('rev-parse',self.branch).strip(),r['bin_commit'])
    def test_primary_data_and_oversized_files_are_rejected_before_publication(self):
        for path,raw in [('NativeChecks/raw.json',b'{}\n'),(SCOPE+'../raw.json',b'{}\n'),(SCOPE+'raw.json',b'x'*(1024**2+1))]:
            with self.assertRaisesRegex(ValueError,'publication_scope'):self.publish({path:raw})

if __name__=='__main__':unittest.main()
