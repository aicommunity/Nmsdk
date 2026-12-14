"""New source transport checks; run only inside an owned server Job."""
import hashlib
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import unittest
import zlib

import p7_bounded_materialization as subject

SCOPE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7'


class BoundedP7MaterializationTests(unittest.TestCase):
    def setUp(self):
        self.temporary=tempfile.TemporaryDirectory(prefix='ax447-')
        self.addCleanup(self.temporary.cleanup)
        self.base=Path(self.temporary.name);self.repo=self.base/'repo';self.repo.mkdir()
        self.git=shutil.which('git');self.assertTrue(self.git)
        self.environment=dict(os.environ,GIT_CONFIG_GLOBAL='NUL',GIT_CONFIG_NOSYSTEM='1',GIT_NO_LAZY_FETCH='1')
        self.run_git('init','--quiet','--template=','--initial-branch=axone_fixture')
        self.values={SCOPE+'/a.json':b'{"sequence":1}\r\n',SCOPE+'/b.json':b'',SCOPE+'/z.json':b'{"sequence":3}\n'}
        for name,raw in {**self.values,'Docs/unrelated.txt':b'unrelated scope must not be traversed\n'}.items():
            path=self.repo/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        self.run_git('add','--all')
        self.run_git('-c','user.name=Axone fixture','-c','user.email=axone-fixture@invalid',
                     '-c','commit.gpgsign=false','-c','core.hooksPath='+str(self.base/'no-hooks'),
                     'commit','--quiet','-m','bounded source fixture')
        self.commit=self.run_git('rev-parse','HEAD').decode().strip()
        self.output=self.base/'output';self.output.mkdir();self.error_path=self.base/'reader.stderr.log'

    def run_git(self,*arguments):
        done=subprocess.run([self.git,'-c','gc.auto=0','-c','maintenance.auto=false','-c','core.autocrlf=false',
                             '-C',str(self.repo),*arguments],capture_output=True,env=self.environment,
                            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        self.assertEqual(done.returncode,0,done.stderr.decode(errors='replace'));return done.stdout

    def materialize(self,**limits):
        return subject.materialize(self.git,self.repo,self.commit,SCOPE,self.output,stderr_path=self.error_path,
                                   maximum_files=limits.pop('maximum_files',10),
                                   maximum_source_bytes=limits.pop('maximum_source_bytes',1000),**limits)

    def own_blob(self,path):
        oid=self.run_git('rev-parse',self.commit+':'+path).decode().strip()
        target=self.repo/'.git/objects'/oid[:2]/oid[2:]
        self.assertTrue(target.is_relative_to(self.repo/'.git/objects'));self.assertTrue(target.is_file())
        self.assertTrue(target.resolve().is_relative_to((self.repo/'.git/objects').resolve()))
        target.chmod(stat.S_IREAD|stat.S_IWRITE)
        return target

    def test_real_git_round_trip_preserves_every_byte(self):
        result=self.materialize(expected_files=3,expected_bytes=sum(map(len,self.values.values())))
        self.assertEqual(set(result),set(self.values))
        for name,raw in self.values.items():
            self.assertEqual((self.output/name).read_bytes(),raw)
            self.assertEqual(result[name],dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))

    def test_missing_unrelated_blob_does_not_trigger_archive_traversal(self):
        self.own_blob('Docs/unrelated.txt').unlink()
        self.assertEqual(set(self.materialize()),set(self.values))

    def test_file_quota_refuses_whole_scope_before_any_write(self):
        with self.assertRaisesRegex(ValueError,'full_scope_budget'):self.materialize(maximum_files=2)
        self.assertEqual(list(self.output.iterdir()),[]);self.assertFalse(self.error_path.exists())

    def test_byte_quota_refuses_whole_scope_before_any_write(self):
        with self.assertRaisesRegex(ValueError,'full_scope_budget'):self.materialize(maximum_source_bytes=1)
        self.assertEqual(list(self.output.iterdir()),[])

    def test_measured_source_binding_refuses_changed_roster(self):
        with self.assertRaisesRegex(ValueError,'measured_source_count_changed'):self.materialize(expected_files=4)
        self.assertEqual(list(self.output.iterdir()),[])

    def test_existing_source_is_never_overwritten(self):
        target=self.output/(SCOPE+'/a.json');target.parent.mkdir(parents=True);target.write_bytes(b'preserved attempt')
        with self.assertRaises(FileExistsError):self.materialize()
        self.assertEqual(target.read_bytes(),b'preserved attempt')

    def test_corrupted_last_blob_is_detected_before_writing_it(self):
        name=SCOPE+'/z.json';target=self.own_blob(name)
        packet=zlib.decompress(target.read_bytes());header,raw=packet.split(b'\0',1)
        target.write_bytes(zlib.compress(header+b'\0'+bytes([raw[0]^1])+raw[1:]))
        with self.assertRaises(ValueError):self.materialize()
        self.assertFalse((self.output/name).exists())
        first=self.output/(SCOPE+'/a.json')
        if first.exists():self.assertEqual(first.read_bytes(),self.values[SCOPE+'/a.json'])

    def test_listing_rejects_traversal_duplicate_symlink_and_oversized_member(self):
        oid='a'*40
        def line(name,mode='100644',size=1):return (mode+' blob '+oid+' '+str(size)+'\t'+name+'\0').encode()
        good=line(SCOPE+'/ok.json')
        cases=[line(SCOPE+'/../escape'),line(SCOPE+'/.. /escape'),line(SCOPE+'/NUL.json'),
               good+good,line(SCOPE+'/link','120000'),
               line(SCOPE+'/oversized',size=subject.MIB+1)]
        for raw in cases:
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    subject.declared(raw,SCOPE,maximum_files=10,maximum_source_bytes=2*subject.MIB)

    def test_full_scope_above_old_ten_thousand_limit_is_accounted(self):
        raw=b''.join(('100644 blob '+format(i,'040x')+' 1\t'+SCOPE+'/item'+str(i)+'.json\0').encode()
                     for i in range(35642))
        rows=subject.declared(raw,SCOPE,maximum_files=35642,maximum_source_bytes=35642)
        self.assertEqual(len(rows),35642);self.assertEqual(sum(r['bytes'] for r in rows.values()),35642)
        with self.assertRaisesRegex(ValueError,'full_scope_budget'):
            subject.declared(raw,SCOPE,maximum_files=35641,maximum_source_bytes=35642)


if __name__ == '__main__':unittest.main()
