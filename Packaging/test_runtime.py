"""Small offline negative tests for the runtime handoff."""
import sys
from pathlib import Path
import tempfile
import unittest

from launcher_pair import checked_setup,pair,output
from layout import digest,document,write_new,measure
from native import native_files,locations,TARGETS,WIN_CRT
from release import paired_exports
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

    def test_matching_local_export_pair(self):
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
            stage=area/'version03'
            stage.mkdir()
            rows=''.join(f'{measure(src/p)[1]}  {p}\n' for p in files)
            write_new(stage/'inputs.sha256',rows.encode())
            records=[]
            for n in ('','Console','Portal','Dispatcher','Compute')+(('CourseCompute',)if dev else ()):
                p='c/'+('runtime' if n in ('','Console') else 'portal')+'/Release/NeuroModeler'+n
                dest=area/p
                dest.parent.mkdir(parents=True,exist_ok=True)
                write_new(dest,b'local')
                records.append(f'{measure(dest)[1]}  {p}\n')
            write_new(stage/'native.sha256',''.join(records).encode())
            write_new(area/'c/CMakeCache.txt',f'CMAKE_HOME_DIRECTORY:INTERNAL={src}\n'.encode())
            return area/'c'
        roots['baseBuild']=create('base',False)
        roots['developerBuild']=create('addon',True)
        roots['source']=self.root/'base/src'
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
