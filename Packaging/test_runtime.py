"""Small offline negative tests for the runtime handoff."""
import sys
import subprocess
from pathlib import Path
import tempfile
import unittest

from launcher_pair import checked_setup,pair,output
from layout import digest,document,write_new,measure
from native import native_files,locations,TARGETS,WIN_CRT,core22_files,check_core22_file
from native import vc143_files,check_vc143_file
from release import paired_exports,materialize
from runtime_inputs import write_set



class Runtime(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)

    def test_components_by_platform(self):
        for target in TARGETS:
            gui,portal,devgui,course=locations(target)
            files=native_files(target)
            for name in (gui,portal,devgui,course):
                self.assertIn(name+'qt.conf',files)
                self.assertIn(name+'THIRD-PARTY-NOTICES.txt',files)
                if target.startswith('win'):
                    for module in WIN_CRT:
                        self.assertIn(name+module,files)
                else:
                    for module in ('libssl.so','libssl.so.3','libcrypto.so','libcrypto.so.3','libz.so.1'):
                        self.assertIn(name+'lib/'+module,files)
                    self.assertEqual(name+'plugins/tls/libqopensslbackend.so' in files,target.endswith('6'))
            if target.endswith('6'):
                for name in (gui,devgui):
                    for key in ('OpenGL','OpenGLWidgets','DBus','SvgWidgets','XcbQpa'):
                        self.assertIn(name+'lib/libQt6'+key+'.so.6',files)
            self.assertFalse(any('Launcher' in name for name in files))

    def test_core22_inventory_is_explicit(self):
        for target in ("win-x64-qt5", "linux-x64-qt5"):
            with self.assertRaises(ValueError):
                native_files(target, True)
        target = "linux-x64-qt6"
        baseline = native_files(target)
        expanded = native_files(target, True)
        self.assertEqual(native_files(target), baseline)
        self.assertEqual({k:expanded[k] for k in baseline}, baseline)
        names = core22_files()
        self.assertEqual(len(names), 46)
        self.assertEqual(sum(r["size"] for r in names.values()), 43090648)
        added = set(expanded).difference(baseline)
        self.assertEqual(len(added), 108)
        for i, folder in enumerate(locations(target)):
            paths = [k for k in added if k.startswith(folder)]
            self.assertEqual(len(paths), 8 if i % 2 else 46)
            self.assertEqual(sum(names[Path(k).name]["size"] for k in paths), 36044656 if i % 2 else 43090648)
            self.assertIn(folder+"lib/libicui18n.so.70", paths)
            self.assertIn(folder+"lib/libproxy.so.1", paths)
            for path in paths:
                self.assertEqual(expanded[path], ("developer" if i>=2 else "base","lib"))

    def test_core22_changed_file(self):
        for name, row in core22_files().items():
            check_core22_file(name,row["size"],row["sha256"])
            with self.assertRaises(ValueError):
                check_core22_file(name,row["size"]+1,row["sha256"])
            with self.assertRaises(ValueError):
                check_core22_file(name,row["size"],"0"*64)

    def test_vc143_pinned_libraries(self):
        for target in ('linux-x64-qt5','linux-x64-qt6'):
            with self.assertRaises(ValueError):
                native_files(target,vc143=True)
        target='win-x64-qt5'
        with self.assertRaises(ValueError):
            native_files(target,core22=True,vc143=True)
        baseline=native_files(target)
        updated=native_files(target,vc143=True)
        self.assertEqual(len(set(updated)-set(baseline)),14)
        self.assertEqual({k.replace('-vc145-','-vc143-'): v for k,v in baseline.items()},updated)
        rows=vc143_files()
        self.assertEqual(len(rows),11)
        self.assertEqual(sum(r['size'] for r in rows.values()),1481744)
        self.assertEqual(sum(Path(k).name in rows for k in updated),30)
        for k,r in rows.items():
            check_vc143_file('runtime/'+k,r['size'],r['sha256'])
            for n,h in ((r['size']+1,r['sha256']),(r['size'],'0'*64)):
                with self.assertRaises(ValueError):
                    check_vc143_file(k,n,h)
            if k.startswith('boost_'):
                with self.assertRaises(ValueError):
                    check_vc143_file(k.replace('vc143','vc145'),r['size'],r['sha256'])

    def test_no_vc143_release_plan(self):
        plan=self.root/'plan.json'
        common=[sys.executable,'-B',str(Path(__file__).with_name('packages.py')),'template',
                '--plan',str(plan),'--version','1.2.3.4','--target','win-x64-qt5']
        for option in (['--vc143'],['--export-records',str(self.root)]):
            result=subprocess.run(common+option,capture_output=True)
            self.assertNotEqual(result.returncode,0)
            self.assertIn(b'VC143',result.stderr)
            self.assertFalse(plan.exists())

    def test_trial_license(self):
        src=self.root/'src'
        src.mkdir()
        roots=dict(source=src,trialLicense=self.root)
        filename='license.txt'
        lock=dict(schema=2,files=[['source',filename,1,digest(b'x')]],pins={filename:digest(b'x')})
        license_file=self.root/filename
        write_new(license_file,b'x')
        self.assertEqual(materialize(roots,lock)['files'],[['trialLicense',filename,1,digest(b'x')]])
        license_file.write_bytes(b'y')
        with self.assertRaisesRegex(ValueError,'Unreviewed source'):
            materialize(roots,lock)
        write_new(src/filename,b'x')
        with self.assertRaisesRegex(ValueError,'Ambiguous licence'):
            materialize(roots,lock)

    def test_separate_launcher(self):
        win=sys.platform=='win32'
        raw=(b'MZ'+bytes(58)+b'\x40\0\0\0PE\0\0\x64\x86' if win else
             b'\x7fELF\x02\x01'+bytes(12)+b'\x3e\x00')
        ext='.exe' if win else ''
        setup=self.root/('NeuroModelerSetup'+ext)
        launcher=self.root/('NeuroModelerLauncher'+ext)
        index=self.root/'layout.json'
        write_new(setup,raw+b'S')
        write_new(launcher,raw+b'L')
        target='win-x64-qt5' if win else 'linux-x64-qt6'
        data=dict(schema=1,target=target,version='0.0.0.1',qt=TARGETS[target][1],parts={},files={},
                  setup=dict(name=setup.name,size=setup.stat().st_size,sha256=measure(setup)[1]))
        write_new(index,document(data))
        args=[target,index,measure(index)[1],launcher,measure(launcher)[1],setup]
        embedded=checked_setup(target,index,args[2],setup)
        record=pair(*args)
        self.assertEqual(embedded,{k:v for k,v in record.items() if k!='launcher'})
        with self.assertRaises(ValueError):
            checked_setup(target,index,'b'*64,setup)
        self.assertEqual(record['scope'],'local-test')
        dest=self.root/'Pair'
        self.assertEqual(output(record,launcher,dest,True),output(record,launcher,dest,False))
        (dest/launcher.name).write_bytes(raw)
        with self.assertRaises(ValueError):
            output(record,launcher,dest,False)
        for i in [2,4]:
            other=args.copy()
            other[i]='a'*64
            with self.assertRaises(ValueError):
                pair(*other)
        setup.write_bytes(raw+b'G')
        with self.assertRaises(ValueError):
            checked_setup(target,index,args[2],setup)
        with self.assertRaises(ValueError):
            pair(*args)

    def test_changed_notice_vetoes_stage(self):
        name='Portal/Win/THIRD-PARTY-NOTICES.txt'
        approved=b'exact first text'
        record={'files':{name:dict(size=len(approved),sha256=digest(approved))}}
        out=self.root/'runtime'
        with self.assertRaisesRegex(ValueError,'changed'):
            write_set(out,record,{name:b'other'},True)
        self.assertFalse(out.exists())
        write_set(out,record,{name:approved},True)
        self.assertEqual((out/name).read_bytes(),approved)

    def _trial_exports(self,records=None):
        windows=records is not None
        build='build' if windows else 'c'
        files={'CMakeLists.txt':b'c','Libraries/Libraries.cpp':b'l','cmake/PublicProfile.cmake':b'r',
               '.gitmodules':b'm','Docs/ResearchPortal/PortalAssets.json':b'a',
               'Docs/ResearchPortal/PilotData.json':b'd','App/LauncherProfileLayout.h':b'h\n'}
        roots={}
        def create(name,dev):
            area=self.root/name
            src=area/'src'
            for path,raw in files.items():
                dest=src/path
                dest.parent.mkdir(parents=True,exist_ok=True)
                write_new(dest,raw if not dev else raw.replace(b'\n',b'\r\n'))
            write_new(src/'other.txt',b'x')
            stage=(records/('developer' if dev else 'standard') if windows else area)/'version03'
            stage.mkdir(parents=True)
            rows=''.join(f'{measure(src/p)[1]}  {p}\n' for p in files)
            if windows:
                rows+=f'{digest(b"x")}  other.txt\n'
            write_new(stage/'inputs.sha256',rows.encode())
            images=[]
            for n in ('','Console','Portal','Dispatcher','Compute')+(('CourseCompute',)if dev else ()):
                p=build+'/'+('runtime' if n in ('','Console') else 'portal')+'/Release/NeuroModeler'+n+('.exe' if windows else '')
                dest=area/p
                dest.parent.mkdir(parents=True,exist_ok=True)
                write_new(dest,b'local')
                images.append(f'{measure(dest)[1]}  {p}\n')
            write_new(stage/'native.sha256',''.join(images).encode())
            write_new(area/build/'CMakeCache.txt',f'CMAKE_HOME_DIRECTORY:INTERNAL={src}\n'.encode())
            return area/build
        roots['baseBuild']=create('base',False)
        roots['developerBuild']=create('addon',True)
        roots['source']=self.root/'base/src'
        return roots

    def test_windows_license_in_both_source_trees(self):
        records=self.root/'receipts'
        roots=self._trial_exports(records)
        for build,kind in [('baseBuild','standard'),('developerBuild','developer')]:
            write_new(roots[build].parent/'src/license.txt',b'x')
            with (records/kind/'version03/inputs.sha256').open('ab') as stream:
                stream.write(f'{digest(b"x")}  license.txt\n'.encode())
        self.assertEqual(paired_exports(roots,True,'version03',records)['files'],9)
        self.assertNotIn('trialLicense',roots)
        write_new(records/'license.txt',b'x')
        with self.assertRaisesRegex(ValueError,'Ambiguous licence'):
            paired_exports(roots,True,'version03',records)

    def test_windows_records(self):
        records=self.root/'receipts'
        roots=self._trial_exports(records)
        write_new(records/'license.txt',b'x')
        self.assertEqual(paired_exports(roots,True,'version03',records)['files'],8)
        self.assertEqual(roots['trialLicense'],records)
        for local,rev,folder in ((False,'version03',records),(True,None,records),
                                 (True,'version03',None),(True,'../version03',records)):
            with self.assertRaises(ValueError):
                paired_exports(roots,local,rev,folder)
        fake=dict(roots,source=self.root)
        with self.assertRaisesRegex(ValueError,'actual source'):
            paired_exports(fake,True,'version03',records)
        for src in ('base','addon'):
            write_new(self.root/src/'src/extra',b'extra')
        with self.assertRaisesRegex(ValueError,'Unrecorded'):
            paired_exports(roots,True,'version03',records)

    def test_windows_developer_mismatch(self):
        records=self.root/'receipts'
        roots=self._trial_exports(records)
        row=records/'developer/version03/native.sha256'
        original=row.read_bytes()
        row.write_bytes(original.splitlines(keepends=True)[0])
        with self.assertRaisesRegex(ValueError,'executable set'):
            paired_exports(roots,True,'version03',records)
        row.write_bytes(original)
        (roots['developerBuild']/'portal/Release/NeuroModelerCourseCompute.exe').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'Different export'):
            paired_exports(roots,True,'version03',records)

    def test_matching_local_export_pair(self):
        roots=self._trial_exports()
        self.assertEqual(paired_exports(roots,True,'version03')['files'],8)
        with self.assertRaises(ValueError):
            paired_exports(roots,False,'version03')
        with self.assertRaises(ValueError):
            paired_exports(roots,True,'../version03')
        path=self.root/'addon/src/other.txt'
        path.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'exports differ'):
            paired_exports(roots,True,'version03')
        path.write_bytes(b'x')
        path=self.root/'addon/src/App/LauncherProfileLayout.h'
        path.write_bytes(b'h\n')
        with self.assertRaisesRegex(ValueError,'Different export'):
            paired_exports(roots,True,'version03')


if __name__=='__main__':
    unittest.main()
