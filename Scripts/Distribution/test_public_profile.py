"""Negative controls for the dedicated profile. No Git, GUI, user projects or network."""
import argparse
from copy import deepcopy
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import public_profile as profile
import check_build_paths as paths


def suite(source, target, read):
    policy=profile.read_policy()
    names=profile.check_guards(policy,read)

    class PublicResources(unittest.TestCase):
        def test_required_guards(self):
            for file in ('NPulseLibrary.h','NPulseLibrary.cpp'):
                selected=profile.CORE+file
                def remove_guard(key):
                    data=read(key)
                    return data.replace(profile.GUARD,b'#if 1') if key==selected else data
                with self.assertRaises(ValueError):
                    profile.check_guards(policy,remove_guard)
                def modify_selected(key):
                    return read(key)+(b'\n// modified\n' if key==selected else b'')
                with self.assertRaises(ValueError):
                    profile.check_guards(policy,modify_selected)
            wrong=deepcopy(policy)
            wrong['pulse'].append(next(iter(names)).decode()+'.cpp')
            with self.assertRaises(ValueError):
                profile.check_guards(wrong,read)

        def test_unreviewed_compilation_unit(self):
            profile.check_units(policy,read,names,(target/profile.COURSE).exists())
            wrong=deepcopy(policy)
            wrong['pulse'].append('NewComponent.cpp')
            with self.assertRaises(ValueError):
                profile.check_units(wrong,read,names,False)
            with self.assertRaises(ValueError):
                profile.check_units(policy,lambda key:read(key)+b'\n// changed\n',names,False)

        def test_course_factory(self):
            for name in ('Factory.cpp','Factory.h'):
                path=profile.COURSE+name
                wrong=deepcopy(policy)
                del wrong['code'][path]
                with self.assertRaisesRegex(ValueError,'Unchecked library registration'):
                    profile.check_units(wrong,read,names,True)
                if (target/profile.COURSE).exists():
                    def changed(key):
                        return read(key)+(b'\n// changed\n' if key==path else b'')
                    with self.assertRaisesRegex(ValueError,'Unreviewed registration'):
                        profile.check_units(policy,changed,names,True)

        def test_published_addresses(self):
            self.assertEqual(len(names),3)
            regular={(lib,name) for lib,name,_ in policy['classes']}
            self.assertEqual(len(regular),324)
            self.assertEqual(sum(row[2] for row in policy['classes']),321)
            self.assertEqual(len(policy['names']),10)
            allowed_files=set(policy['assets'])
            xml=[Path(p) for p in allowed_files if p.startswith('Bin/ClDesc/') and p.endswith('.xml')]
            watch=[Path(p) for p in allowed_files if p.startswith('Bin/WatchPresets/')
                   and not p.endswith('composition.json')]
            self.assertEqual((len(xml),len(watch)),(244,38))
            self.assertTrue(all((p.parts[2],p.stem) in regular for p in xml+watch))
            for path in allowed_files:
                self.assertFalse(profile.forbidden(path.encode(),names))
            self.assertEqual(sum(k.startswith('Bin/Configs/') for k in allowed_files),1961)

        def test_handoff(self):
            data=profile.handoff(target,policy)
            rows={path for path,_,_ in data['files']}
            self.assertEqual(len(rows),2350)
            self.assertEqual(len(rows),len(data['files']))
            self.assertEqual(sum(p.startswith('Bin/') for p in rows),2348)
            self.assertIn(profile.NAMES,rows)
            self.assertFalse(any(k.startswith(profile.COURSE) or k.endswith(('.cpp','.h','.py')) for k in rows))

        def test_dictionary_hashes(self):
            data=profile.dictionaries(policy,read)
            for path,blob in data.items():
                self.assertEqual((target/path).read_bytes(),blob)
                self.assertEqual(profile.content_id(path,blob),policy['assets'][path])
                self.assertFalse(profile.forbidden(blob,names))
            for doc in profile.DOCS:
                path=profile.GUIDE+doc
                obj=profile.read_json(data[path])
                self.assertEqual(len(obj['components']),324)
                digest=profile.digest(profile.canonical(obj)).encode()
                self.assertEqual(data[profile.SCRIPT].count(digest),1)
            rows=profile.read_json(data[profile.GUIDE+profile.DOCS[1]])['components']
            self.assertEqual(sum(len(x['properties']) for x in rows),9648)

        def test_extra_registration_material(self):
            for doc in profile.DOCS:
                path=profile.GUIDE+doc
                book=profile.read_json(read(path))
                book['components'].append(book['components'][0])
                with self.assertRaises(ValueError):
                    profile.dictionaries(policy,lambda key:profile.canonical(book) if key==path else read(key))
            tampered=deepcopy(policy)
            tampered['names'].append('AbsentClass')
            with self.assertRaises(ValueError):
                profile.dictionaries(tampered,read)
            with self.assertRaises(ValueError):
                profile.dictionaries(policy,lambda key:b'bad' if key==profile.SCRIPT else read(key))

        def test_unapproved_or_escaping_resource(self):
            for path in ('/absolute','../outside','unlisted','C:/file'):
                data=('<RCC><qresource><file>'+path+'</file></qresource></RCC>').encode()
                with self.assertRaises(ValueError):
                    profile.verify_qrc('root.qrc',data,{'root.qrc'})
            with TemporaryDirectory() as tmp:
                root=Path(tmp)
                (root/'source').write_bytes(b'approved')
                profile.exact_tree(root,['source'])
                (root/'extra').write_bytes(b'other')
                with self.assertRaises(ValueError):
                    profile.exact_tree(root,['source'])

        def test_mapped_paths(self):
            with TemporaryDirectory() as temp:
                root = Path(temp).resolve()
                build = root / 'Producer Build'
                src = root / 'Исходный каталог'
                res = build / 'lib/Release/Example.lib'
                obj = build / 'App/CMakeFiles/Example.dir/Example.obj'
                image = build / 'runtime/Release/Example'
                for path in (res, image, obj):
                    path.parent.mkdir(parents=True)
                    path.write_bytes(b'src/Example.cpp\0build/Example.obj')
                roots = dict(source=src, build=build)
                def review():
                    return paths.audit(build, 'Release', roots, [image])
                result = review()
                self.assertTrue(result['clean'])
                self.assertEqual(result['counts'], dict(object=1, image=1, library=1))
                for enc in ('utf-8', 'utf-16-le'):
                    for path in (res, image, obj):
                        path.write_bytes(bytes(1024**2 - 7) + str(src / 'file.cpp').encode(enc))
                    result = review()
                    self.assertFalse(result['clean'])
                    self.assertEqual(result['flagged'], result['counts'])
                    for entry in result['files'].values():
                        self.assertEqual(entry['found'], ['source'])
                with self.assertRaises(ValueError):
                    paths.audit(build, 'Release', roots, [image, image])
                with self.assertRaises(ValueError):
                    paths.audit(build, 'Release', roots, [root / 'image'])
                obj.unlink()
                with self.assertRaisesRegex(ValueError, 'Missing objects'):
                    review()

        def test_windows_path_spellings(self):
            prefix = Path.cwd().resolve() / 'SourceTree'
            for enc in ('utf-8', 'utf-16-le'):
                data = str(prefix / 'Unit.cpp').replace('/', '\\').upper().encode(enc)
                needles = paths.terms({'source': prefix}, True)
                found = paths.inspect(BytesIO(data), needles, True, size=5)
                self.assertEqual(found['found'], ['source'])
                self.assertEqual(found['sha256'], profile.digest(data))

        def test_binary_boundaries(self):
            with TemporaryDirectory() as tmp:
                image=Path(tmp)/'image'
                for enc in ('ascii','utf-16-le'):
                    # The temporary file contains only a synthetic identifier.
                    image.write_bytes(bytes(2*1024**2-4)+'TestClass'.encode(enc))
                    with self.assertRaises(ValueError):
                        profile.binary(image,{b'TestClass'})
                    profile.binary(image,{b'AnotherClass'})

    return unittest.defaultTestLoader.loadTestsFromTestCase(PublicResources)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--assets',type=Path,required=True)
    args=parser.parse_args()
    cases=suite(args.source,args.assets,lambda p:profile.verified_file(args.source,p).read_bytes())
    raise SystemExit(0 if unittest.TextTestRunner(verbosity=2).run(cases).wasSuccessful() else 1)
