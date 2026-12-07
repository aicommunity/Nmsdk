"""Real offline Git transport checks; no numerical model is simulated here."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from ..git_source_projection import build_projection
from ..git_source_restore import restore_repository


class OfflineProjectionRestore(unittest.TestCase):
    def fixture(self, directory):
        source=directory/'source';source.mkdir()
        def git(*args):
            return subprocess.check_output(['git','-C',str(source),*args],stderr=subprocess.PIPE)
        git('init','--quiet');git('config','user.name','Fixture');git('config','user.email','fixture@localhost')
        git('config','core.autocrlf','false')
        (source/'Scripts').mkdir();(source/'Docs').mkdir()
        (source/'.gitattributes').write_bytes(b'* -text\n')
        (source/'Scripts/worker.py').write_bytes(b'print("original bytes")\r\n')
        (source/'Docs/.gitignore').write_bytes(b'cache/\n')
        (source/'Docs/unselected.txt').write_bytes(b'not part of the selected source\n')
        git('add','.');git('commit','--quiet','-m','source fixture')
        packet=directory/'source.pack';projection=build_projection(source,git('rev-parse','HEAD').decode().strip(),['Scripts/'],packet)
        projection['pack']['path']=packet.name
        return source,projection

    def test_offline_checkout_preserves_bytes_and_unmaterialized_git_policy(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory=Path(temporary).resolve();source,p=self.fixture(directory);target=directory/'restored'
            result=restore_repository(target,p,directory)
            self.assertEqual((target/'Scripts/worker.py').read_bytes(),(source/'Scripts/worker.py').read_bytes())
            self.assertFalse((target/'Docs/unselected.txt').exists())
            policy=subprocess.check_output(['git','-C',str(target),'show',p['commit']+':Docs/.gitignore'])
            self.assertEqual(policy,b'cache/\n');self.assertEqual(result['selected_files'],1)
            self.assertEqual(subprocess.check_output(['git','-C',str(target),'status','--porcelain']),b'')

    def test_corrupt_packet_and_nonempty_destination_are_rejected_before_checkout(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory=Path(temporary).resolve();source,p=self.fixture(directory);packet=directory/'source.pack'
            original=packet.read_bytes();packet.write_bytes(original+b'corruption');target=directory/'rejected'
            with self.assertRaisesRegex(ValueError,'packet_changed'):restore_repository(target,p,directory)
            self.assertFalse(target.exists());packet.write_bytes(original)
            target.mkdir();(target/'keep.txt').write_bytes(b'owned elsewhere')
            with self.assertRaisesRegex(ValueError,'not_empty'):restore_repository(target,p,directory)
            self.assertEqual((target/'keep.txt').read_bytes(),b'owned elsewhere')

    def test_large_sdk_selection_uses_stdin_instead_of_a_long_command_line(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory=Path(temporary).resolve();source,p=self.fixture(directory);target=directory/'restored'
            p['prefixes'] += ['Absent/declared-SDK-prefix-'+str(i).zfill(5) for i in range(4000)]
            calls=[]
            def git(directory,*args,raw=None):
                calls.append((args,raw))
                result=subprocess.run(['git','-C',str(directory),'-c','core.autocrlf=false',*args],
                    input=raw,capture_output=True,timeout=120)
                self.assertEqual(result.returncode,0,result.stderr.decode(errors='replace'))
                return result.stdout
            restore_repository(target,p,directory,git_command=git)
            sparse=[(args,raw)for args,raw in calls if args[:2]==('sparse-checkout','set')]
            self.assertEqual(len(sparse),1);args,patterns=sparse[0]
            self.assertEqual(args,('sparse-checkout','set','--no-cone','--stdin'))
            self.assertGreater(len(patterns),32768)
            self.assertEqual(patterns.decode().splitlines(),['!/*',*('/'+v for v in p['prefixes'])])
            self.assertEqual((target/'Scripts/worker.py').read_bytes(),(source/'Scripts/worker.py').read_bytes())

    def test_prefix_line_breaks_and_nul_are_rejected_before_git_initialization(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory=Path(temporary).resolve();_,p=self.fixture(directory)
            for value in ['Scripts/\nDocs/','Scripts/\rDocs/','Scripts/\0Docs/']:
                changed={**p,'prefixes':[value]};target=directory/'rejected'
                with self.assertRaisesRegex(ValueError,'unsafe_prefix'):restore_repository(target,changed,directory)
                self.assertFalse(target.exists())
