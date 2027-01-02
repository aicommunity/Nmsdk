"""Negative controls for packaged identity, filtered inputs and native source selection."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from layout import HERE,digest,document,load,measure,write_new
from native import TARGETS
from packages import proposal,check_plan
from release import build_label, local_identity
from native import CHECKS
from release import (ROOTS, MODULES, build_tree, canonical_hash, handoff, identity,
                     materialize, module_names, source_id, version_ok)
from runtime import slots,stage


class Delivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lock=load(HERE/'Inputs.json')

    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.revisions={name:digest(name.encode())[:40] for name in ROOTS}

    def project(self):
        src=self.root/'src'
        src.mkdir()
        text=''
        for name in MODULES:
            path=name if name in ('Rdk','Bin') else 'Libraries/'+name
            (src/path).mkdir(parents=True)
            text+=f'[submodule "{name}"]\npath = {path}\n'
        write_new(src/'.gitmodules',text.encode())
        return src

    def test_numeric_version_matches_installer(self):
        for version in ('0.0.0','1.2.3','4294967295.0.1.0'):
            self.assertTrue(version_ok(version))
        for version in ('01.2.3','1.00.3','1.2','1.2.3.4.5','1.2.3+1','1.2.3\n','1.2.4294967296','١.1.1',False):
            self.assertFalse(version_ok(version),version)

    def test_build_labels_and_local_mode(self):
        src=self.project()
        roots={'baseBuild':self.root/'base','developerBuild':self.root/'dev'}
        def write(base,dev):
            for root,label in zip(roots.values(),(base,dev)):
                file=root/'generated/nmsdk_build_version/NmsdkBuildVersion.cpp'
                file.parent.mkdir(parents=True,exist_ok=True)
                file.write_bytes(f'    return "{label}";\n'.encode())
        tag='1.2.3.4-222-gf00d123abc'
        for label in ('0.0.0.1',tag):
            write(label,label)
            self.assertEqual(label,build_label(roots,'0.0.0.1',True))
            with self.assertRaises(ValueError):
                build_label(roots,'0.0.0.1',False)
        for label in ('0.0.0.2','0.0.0.0 (unknown:unknown)','internal/name'):
            write(label,label)
            with self.assertRaises(ValueError):
                build_label(roots,'0.0.0.1',True)
        write(tag,'0.0.0.1')
        with self.assertRaises(ValueError):
            build_label(roots,'0.0.0.1',True)
        write('1.2.3.4','1.2.3.4')
        self.assertEqual('1.2.3.4',build_label(roots,'1.2.3.4',False))
        with self.assertRaises(ValueError):
            build_label(roots,'1.2.3.5',False)
        with self.assertRaises(ValueError):
            build_label(roots,'1.2.3.4',True)
        local_identity(src,self.root,'0.0.0.1',self.lock,tag,True)
        record=load(self.root/'SourceVersion.json')
        self.assertEqual(record['scope'],'local-test')
        self.assertNotIn('sourceRelease',record)
        with self.assertRaises(ValueError):
            local_identity(src,self.root,'0.0.0.2',self.lock,tag,False)

    def test_local_checks_remain_unset(self):
        local=dict(files={},scope='local-test',checks=dict.fromkeys(CHECKS))
        check_plan(local,deepcopy(local),{},None,True)
        with self.assertRaises(ValueError):
            check_plan(local,deepcopy(local),{},None,False)
        with self.assertRaises(ValueError):
            check_plan(local,deepcopy(local),{},self.root,True)
        claimed=deepcopy(local)
        claimed['checks']['installer']=digest(b'false')
        with self.assertRaises(ValueError):
            check_plan(claimed,deepcopy(local),{},None,True)

    def test_closed_revisions(self):
        def generate(ids):
            return source_id('1.2.3',ids,self.lock['profileSha256'],digest(document(self.lock)))
        stamp=generate(self.revisions)
        for key in ROOTS:
            other={**self.revisions,key:'1'*40}
            self.assertNotEqual(generate(other),stamp)
            del other[key]
            with self.assertRaises(ValueError):
                generate(other)
        for invalid in ('HEAD','0'*40,'A'*40,'abc','0'*41):
            with self.assertRaises(ValueError):
                generate({**self.revisions,'Rdk':invalid})
        with self.assertRaises(ValueError):
            generate({**self.revisions,'path':'1'*40})
        public=json.loads(stamp)
        proof=public.pop('sourceRelease')
        self.assertEqual(digest(document(public)),proof)

    def test_identity_readback_checks_every_module(self):
        src=self.project()
        expected=dict(version='1.2.3',revisions=self.revisions)
        write_new(self.root/'versions.json',document(expected))
        created=identity(src,self.root,'1.2.3',self.lock,True)
        self.assertEqual(created,identity(src,self.root,'1.2.3',self.lock))
        with self.assertRaises(ValueError):
            identity(src,self.root,'1.2.4',self.lock)
        expected['revisions']['Bin']='a'*40
        (self.root/'versions.json').write_bytes(document(expected))
        with self.assertRaisesRegex(ValueError,'Changed release identity'):
            identity(src,self.root,'1.2.3',self.lock)
        write_new(src/'Bin/.gitmodules',b'')
        with self.assertRaisesRegex(ValueError,'nested'):
            module_names(src)

    def test_missing_or_new_module(self):
        src=self.project()
        with (src/'.gitmodules').open('a',encoding='utf-8') as f:
            f.write('[submodule "Extra"]\npath = Extra\n')
        with self.assertRaisesRegex(ValueError,'submodule list'):
            module_names(src)

    def test_handoff_deny_modified_or_excess(self):
        approved=[row[1:] for row in self.lock['files'] if row[0]=='assets' and not row[1].startswith('Rdk/')]
        policy=self.lock['profileSha256']
        def check(rows):
            handoff(dict(schema=1,policySha256=policy,files=rows),policy,self.lock)
        check(approved)
        self.assertEqual(len(approved),2350)
        changed=deepcopy(approved)
        changed[-1][2]='1'*64
        for rows in (changed,approved[1:],list(reversed(approved)),[*approved,approved[0]]):
            with self.assertRaises(ValueError):
                check(rows)

    def test_review_normalization_then_exact_bytes(self):
        name='Example.xml'
        pin=digest(b'A\nB\n')
        lock=dict(schema=2,pins={name:pin},files=[['assets',name,4,pin]])
        path=self.root/name
        path.write_bytes(b'A\r\nB\r\n')
        actual=materialize({'assets':self.root},lock)
        self.assertEqual(actual['files'][0][2:],list(measure(path)))
        self.assertNotEqual(actual['files'][0][3],pin)
        self.assertNotEqual(canonical_hash('Example.dat',path.read_bytes()),pin)
        path.write_bytes(b'A\nC\n')
        with self.assertRaisesRegex(ValueError,'Unreviewed source'):
            materialize({'assets':self.root},lock)

    def test_never_take_programs_from_external_runtime(self):
        for target in TARGETS:
            expected=proposal(self.lock,target,'1.0.0')
            files=expected['files']
            self.assertEqual(set(slots(target)),{name for name,x in files.items() if x['root']=='native'})
            for entry in files.values():
                if entry['kind']=='program':
                    root='baseBuild' if entry['part']=='base' else 'developerBuild'
                    self.assertEqual(entry['root'],root)
                    self.assertIn('/Release/',entry['path'])
            self.assertEqual(files['Developer/PulseExample/SourceVersion.json']['root'],'identity')
            self.assertIn('Developer/PulseExample/tests/Palette.h',files)
            self.assertTrue(all('CourseSlowConsole' not in path for path in files))

    def test_incomplete_runtime_not_published(self):
        out=self.root/'bin'
        source=self.root/'source'
        source.write_bytes(b'changed')
        with self.assertRaises(ValueError):
            stage({'setup':(source,{'sha256':digest(b'a'),'size':1})},out)
        self.assertFalse(out.exists())

    def test_separate_build_directories(self):
        src=self.project()
        root=self.root/'build'
        root.mkdir()
        cache=root/'CMakeCache.txt'
        fields=dict(NMSDK_PUBLIC_PROFILE='ON',NMSDK_PUBLIC_BUILD_KIND='standard',
                    NMSDK_DEVELOPER_EXAMPLE='OFF',NMSDK_PORTAL_NETWORK='ON',NMSDK_PUBLIC_TESTS='ON',
                    NMSDK_USE_WEBENGINE='OFF',RDK_LLM_BUILD_EMBEDDED='OFF',
                    CMAKE_HOME_DIRECTORY=src,CMAKE_CACHEFILE_DIR=root)
        def save():
            cache.write_text(''.join(f'{k}:INTERNAL={v}\n' for k,v in fields.items()),encoding='utf-8')
        save()
        self.assertEqual(build_tree(root,src,False),root/'Public/Assets')
        with self.assertRaises(ValueError):
            build_tree(root,src,True)
        for key in fields:
            orig=fields[key]
            fields[key]='stale'
            save()
            with self.assertRaises(ValueError,msg=key):
                build_tree(root,src,False)
            fields[key]=orig


if __name__=='__main__':
    unittest.main()
