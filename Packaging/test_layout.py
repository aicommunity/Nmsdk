"""Small fixtures only. No installation, no real binary execution, no network."""
from copy import deepcopy
import struct
from pathlib import Path
import tempfile
import unittest
import zipfile

from layout import (HERE,create,digest,document,load,produce,safe_file,safe_path,
                    validate_names,verify_tree,write_new)
from packages import proposal,check_plan,native_format,binding
from native import TARGETS,CHECKS
from plans import verify_frame


class Packages(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.work=self.root/'inputs'
        self.work.mkdir()
        self.roots={'src':self.work}
        self.plan={'schema':1,'target':'win-x64-qt5','version':'1.0.0','qt':'5.15.2','files':{}}
        files=[('bootstrap','Setup.exe',b'installer'),('base','Bin/Help/ru/manual.html',b'page\r\n'),
               ('base','Bin/Example/Description.rtf',b''),('base','Bin/Model.xml',b'<Model/>'),
               ('developer','Developer/Example.h',b'void reset();')]
        for part,path,raw in files:
            target=self.work/path
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(raw)
            self.plan['files'][path]={'part':part,'size':len(raw),'sha256':digest(raw),
                                      'root':'src','path':path,'kind':'data','executable':part=='bootstrap'}
        self.out=self.root/'artifacts'
        self.report=create(self.plan,self.roots,self.out)

    def test_equal_delivery(self):
        self.assertEqual(self.report,produce(self.plan,self.roots,self.out,False))
        with zipfile.ZipFile(self.out/'Lite.zip') as lite,zipfile.ZipFile(self.out/'Full.zip') as full:
            self.assertEqual(set(lite.namelist()),{'Setup.exe','layout.json'})
            for entry in lite.namelist():
                self.assertEqual(lite.read(entry),full.read(entry))
            for part in ('base','developer'):
                path=part+'.zip'
                self.assertEqual(full.read('payload/'+path),(self.out/path).read_bytes())
        self.assertEqual(self.report['parts']['developer']['requiresBase'],self.report['parts']['base']['sha256'])
        second=self.root/'B'
        (self.work/'secret.txt').write_bytes(b'excluded')
        self.assertEqual(create(self.plan,self.roots,second),self.report)
        for file in self.out.iterdir():
            self.assertEqual(file.read_bytes(),(second/file.name).read_bytes())

    def test_exact_installed_tree(self):
        staged=self.root/'clean'
        staged.mkdir()
        for part in ('base','developer'):
            with zipfile.ZipFile(self.out/(part+'.zip')) as z:
                for n in z.namelist():
                    dest=staged/safe_path(n)
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    dest.write_bytes(z.read(n))
            verify_tree(self.plan,staged,part=='developer')
        with self.assertRaises(ValueError):
            verify_tree(self.plan,staged,False)
        p=staged/'Bin/Model.xml'
        p.write_bytes(b'<model/>')
        with self.assertRaises(ValueError):
            verify_tree(self.plan,staged,True)
        p.write_bytes((self.work/'Bin/Model.xml').read_bytes())
        (staged/'EventsLog').mkdir()
        with self.assertRaises(ValueError):
            verify_tree(self.plan,staged,True)

    def test_each_carrier_and_archive(self):
        for name in ('Lite.zip','Full.zip','base.zip','developer.zip','layout.json'):
            path=self.out/name
            original=path.read_bytes()
            for modified in (original+b'changed', original[:-1],bytes([original[0]^1])+original[1:]):
                path.write_bytes(modified)
                with self.assertRaises(ValueError,msg=name):
                    produce(self.plan,self.roots,self.out,False)
            path.write_bytes(original)

    def test_foreign_content_even_if_file_list_looks_valid(self):
        target=self.out/'base.zip'
        with zipfile.ZipFile(target,'a') as z:
            z.writestr('../outside','no')
        with self.assertRaises(ValueError):
            produce(self.plan,self.roots,self.out,False)
        self.assertFalse((self.root/'outside').exists())

    def test_preserve_old_and_no_partial_publication(self):
        with self.assertRaises(ValueError):
            create(self.plan,self.roots,self.out)
        p=self.work/'Bin/Help/ru/manual.html'
        p.write_bytes(b'page\n')
        with self.assertRaises(ValueError):
            create(self.plan,self.roots,self.root/'second')
        self.assertFalse((self.root/'second').exists())
        with self.assertRaises(ValueError):
            produce(self.plan,self.roots,self.out,False)

    def test_addon_binding_and_base_mismatch(self):
        plan=deepcopy(self.plan)
        old=self.report['parts']
        model=self.work/'Bin/Model.xml'
        model.write_bytes(b'<Model/>\n')
        plan['files']['Bin/Model.xml'].update(size=9,sha256=digest(model.read_bytes()))
        new=create(plan,self.roots,self.root/'Different')['parts']
        self.assertNotEqual(old['base']['sha256'],new['base']['sha256'])
        self.assertNotEqual(old['developer']['requiresBase'],new['developer']['requiresBase'])
        self.assertEqual(old['developer']['sha256'],new['developer']['sha256'])
        with self.assertRaises(ValueError):
            produce(plan,self.roots,self.out,False)

    def test_proof_pins(self):
        expected={**deepcopy(self.plan),'checks':dict.fromkeys(CHECKS)}
        plan=deepcopy(expected)
        for key in CHECKS:
            report=(key+' test fixture').encode()
            write_new(self.root/(key+'.report'),report)
            note=document(dict(check=key,accepted=True,binding=binding(plan),reportSha256=digest(report)))
            write_new(self.root/(key+'.json'),note)
            plan['checks'][key]=digest(note)
        check_plan(plan,deepcopy(expected),self.roots,self.root)
        for key in ('version','target'):
            different=deepcopy(plan)
            different[key]='other'
            with self.assertRaisesRegex(ValueError,'Wrong evidence'):
                check_plan(different,deepcopy(expected),self.roots,self.root)
        (self.root/'classRegistry.report').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'changed facts'):
            check_plan(plan,deepcopy(expected),self.roots,self.root)

    def test_qt_revision(self):
        from unittest.mock import patch
        dll=self.root/'qt.dll'
        dll.write_bytes(b'MZ'+bytes(58)+struct.pack('<I',64)+b'PE\x00\x00\x64\x86')
        with patch('packages.sys.platform','win32'),patch('packages.windows_version',return_value='5.15.19.0'):
            with self.assertRaisesRegex(ValueError,'Different Qt'):
                native_format(dll,'qt','win-x64-qt5')

    def test_links(self):
        link=self.work/'forward'
        try:
            link.symlink_to(self.work/'Bin',target_is_directory=True)
        except OSError:
            import sys
            if sys.platform!='win32':
                raise
            import _winapi
            _winapi.CreateJunction(str(self.work/'Bin'),str(link))
        try:
            with self.assertRaises(ValueError):
                safe_file(self.work,'forward/Model.xml')
        finally:
            if link.is_symlink():
                link.unlink()
            else:
                link.rmdir()

    def test_names_and_duplicates(self):
        for name in ('../Config','A/../B','A//B','/base','C:/drive',r'A\B','A/CON.txt','a.','X/.git/data',
                     'тест.txt','with space.txt','a.txt:stream','Scripts/run.py','configs/Users/input','internal/develop_uni/xx','data/archive.zip'):
            with self.assertRaises(ValueError,msg=name):
                safe_path(name)
        for names in (['a','A'],['x/y','x/y'],['B/first','b/second'],['B','b/b']):
            with self.assertRaises(ValueError):
                validate_names(names)
        p=self.root/'duplicate.json'
        p.write_bytes(b'{"sha":"A","sha":"B"}')
        with self.assertRaises(ValueError):
            load(p)


class Inventory(unittest.TestCase):
    def test_complete_scopes(self):
        frozen=load(HERE/'Inputs.json')
        self.assertEqual(len(frozen['variants']),340)
        self.assertEqual(len({x[-1] for x in frozen['variants']}),338)
        for target in TARGETS:
            plan=proposal(frozen,target,'1.2.3')
            files=plan['files']
            self.assertEqual(sum(f['kind']=='setup' for f in files.values()),1)
            self.assertEqual(sum(f['kind']=='program' for f in files.values() if f['part']=='base'),5)
            self.assertEqual(sum(f['kind']=='program' for f in files.values() if f['part']=='developer'),3)
            self.assertTrue(all(files[row[-1]]['part']=='base' for row in frozen['variants']))
            self.assertEqual(len([s for s in files if s.endswith('/Fig5.dat')]),2)
            self.assertFalse(any(s.endswith(('/History.xml','/settings.qt','.py')) for s in files))
            self.assertEqual([s for s in files if s.endswith('/Naming.json')],['Bin/ClDesc/PulseLibrary/Naming.json'])
            self.assertEqual(sum(f['root']=='assets' and s.startswith('Bin/') and s==f['path'] for s,f in files.items()),2348)
            self.assertEqual(sum(s.startswith('Developer/PulseExample/') for s in files),20)
            for name in ('Factory.cpp','Factory.h'):
                self.assertEqual(files['Developer/PulseExample/'+name]['root'],'source')
            self.assertEqual(sum(f['root']=='baseBuild' for f in files.values()),5)
            self.assertEqual(sum(f['root']=='developerBuild' for f in files.values()),3)
            self.assertEqual(sum('/Styles/' in s for s in files),18)
            self.assertTrue(all(f['root']=='assets' for s,f in files.items() if s.endswith(('Fig5.dat','Iris2022.json'))))
            self.assertTrue(all(files[f]['part']=='developer' for f in files if f.startswith('Developer/')))
            with self.assertRaises((OSError,ValueError)):
                check_plan(deepcopy(plan),deepcopy(plan),{},HERE)
            altered=deepcopy(plan)
            del altered['files']['license.txt']
            with self.assertRaises(ValueError):
                check_plan(altered,plan,{},HERE)

    def test_reference_frame(self):
        import zlib
        raw=bytes(16)
        compressed=(16).to_bytes(4,'big')+zlib.compress(raw)
        header={'version':1,'rows':1,'columns':['t','y']}
        verify_frame(compressed,header,digest(raw))
        for blob in (compressed+b'x',compressed[:-1],(8).to_bytes(4,'big')+compressed[4:]):
            with self.assertRaises(ValueError):
                verify_frame(blob,header,digest(raw))
        with self.assertRaises(ValueError):
            verify_frame(compressed,header,digest(bytes(8)))

    def test_private_trainer_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            image=Path(tmp)/'Sample'
            elf=b'\x7fELF\x02\x01'+bytes(12)+b'\x3e\x00'
            pe=b'MZ'+bytes(58)+struct.pack('<I',64)+b'PE\0\0\x64\x86'
            for abi,header in [('linux-x64-qt6',elf),('win-x64-qt5',pe)]:
                image.write_bytes(header+b'NSynapseTrainerStdp')
                native_format(image,'program',abi)
                for text in ('DeltaW.txt','DELTAT.TXT','D:/Users/Sample/test.log',r'c:\users\sample\file'):
                    for enc in ['ascii','utf-16-le']:
                        with self.subTest(abi=abi,name=text,codec=enc):
                            image.write_bytes(header+bytes(1024**2-len(header)-5)+text.encode(enc))
                            with self.assertRaisesRegex(ValueError,'User profile'):
                                native_format(image,'program',abi)

    def test_wrong_abi_and_restricted_class(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'Sample'
            header=b'\x7fELF\x02\x01'+bytes(12)+b'\x3e\x00'
            p.write_bytes(header)
            with self.assertRaises(ValueError):
                native_format(p,'program','win-x64-qt5')
            for encoding in ['ascii','utf-16-le']:
                p.write_bytes(header+('time'+'learner').encode(encoding))
                with self.assertRaises(ValueError):
                    native_format(p,'program','linux-x64-qt6')


if __name__=='__main__':
    unittest.main()
