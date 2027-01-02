"""Exact target paths for native files. No directory fallback, globs or PATH discovery."""
from functools import lru_cache
from pathlib import Path
from layout import HERE, digest, load, require, safe_path

TARGETS={'win-x64-qt5':('Win','5.15.2'), 'linux-x64-qt5':('Linux','5.15.3'),
         'linux-x64-qt6':('Linux','6.2.4')}
GUI=('NeuroModeler','NeuroModelerConsole')
SERVICES=('NeuroModelerPortal','NeuroModelerDispatcher','NeuroModelerCompute')
COURSE=('NeuroModelerCourseCompute',)
QT_GUI='Charts Core Gui Network SerialPort Sql Svg Widgets Xml'.split()
QT_SERVICE='Core Network'.split()
WIN_CRT='msvcp140.dll msvcp140_1.dll vcruntime140.dll vcruntime140_1.dll'.split()
ELF_GUI='libboost_program_options.so.1.74.0 libboost_thread.so.1.74.0 libboost_filesystem.so.1.74.0 libglog.so.0 libgflags.so.2.2 libunwind.so.8 libcurl.so.4'.split()
ELF_TLS='libssl.so.3 libcrypto.so.3 libssl.so libcrypto.so libz.so.1'.split()
WIN_TOOLS='d3dcompiler_47.dll gflags.dll glog.dll libcurl.dll libEGL.dll libGLESv2.dll opengl32sw.dll z.dll'.split()
WIN_BOOST='atomic chrono container date_time filesystem program_options thread'.split()
WIN_PLUGINS='bearer/qgenericbearer iconengines/qsvgicon imageformats/qgif imageformats/qico imageformats/qjpeg imageformats/qsvg platforms/qwindows sqldrivers/qsqlite styles/qwindowsvistastyle'.split()
ELF_PLUGINS='platforms/libqxcb iconengines/libqsvgicon imageformats/libqgif imageformats/libqico imageformats/libqjpeg imageformats/libqsvg sqldrivers/libqsqlite'.split()
CHECKS={'reviewedContent','portalResources','classRegistry','noUnreleasedBuildInputs','dependencies',
        'licensing','developerBuild','readOnlyProjects','installer','startup'}


def locations(target):
    os,qt=TARGETS[target]
    return ('Bin/Platform/'+os+'/', 'Portal/'+os+'/', 'Bin/Platform/Developer-'+os+'/', 'Portal/Developer-'+os+'/')


CORE22_SHA256 = '18b4e8fb13f2194f5d1b0f8643f3db5cc446dafc32d29f1f92a88c35b6bfd2fb'


@lru_cache(maxsize=1)
def core22_files():
    """Reviewed Ubuntu 22.04 additions for a local Qt 6 test. No host discovery."""
    source = HERE / 'Core22.json'
    require(digest(source.read_bytes().replace(b'\r\n', b'\n')) == CORE22_SHA256, 'Changed Core 22 inventory')
    return load(source)['files']


def check_core22_file(name, size, stamp):
    row = core22_files().get(Path(name).name)
    if row:
        require((size, stamp) == (row['size'], row['sha256']), 'Core 22 library mismatch: '+name)


VC143_SHA256 = 'c2843e0384e033fc3de4a675938ce923d0b10551df23da54acf4d989301e76db'


@lru_cache(maxsize=1)
def vc143_files():
    """Only the Boost and MSVC runtime used by the local VS 2022 trial."""
    source = HERE / 'VC143.json'
    require(digest(source.read_bytes().replace(b'\r\n', b'\n')) == VC143_SHA256, 'Changed VC143 inventory')
    files = load(source)['files']
    expected = set(WIN_CRT) | {'boost_'+n+'-vc143-mt-x64-1_92.dll' for n in WIN_BOOST}
    require(set(files)==expected,'Incomplete VC143 inventory')
    return files


def check_vc143_file(name, size, stamp):
    base = Path(name).name
    if base.startswith('boost_') or base in WIN_CRT:
        row = vc143_files().get(base)
        require(row and (size, stamp)==(row['size'],row['sha256']), 'VC143 library mismatch: '+name)


def native_files(target, core22=False, vc143=False):
    """The build stage arranges these names in a new private tree before a release can be reviewed."""
    require(target in TARGETS,'Unknown target')
    require(not core22 or target=='linux-x64-qt6','Core 22 test requires Qt 6 Linux')
    require(not vc143 or target=='win-x64-qt5','VC143 test requires Qt 5 Windows')
    os,version=TARGETS[target]
    windows=os=='Win'
    qt=version[0]
    ext='.exe' if windows else ''
    result={'NeuroModelerSetup'+ext:('bootstrap','setup')}
    for part,root,programs,gui in zip(('base','base','developer','developer'),locations(target),
                                      (GUI,SERVICES,GUI,COURSE),(True,False,True,False)):
        def add(names,kind):
            for name in names:
                path=safe_path(root+name)
                require(path not in result,'Native file collision')
                result[path]=(part,kind)
        add((name+ext for name in programs),'program')
        components=QT_GUI if gui else QT_SERVICE
        add(['qt.conf'],'qt-conf')
        if windows:
            add(WIN_CRT,'lib')
            add(('Qt'+qt+name+'.dll' for name in components),'qt')
            if gui:
                add(WIN_TOOLS,'lib')
                suffix='-vc143-mt-x64-1_92.dll' if vc143 else '-vc145-mt-x64-1_92.dll'
                add(('boost_'+name+suffix for name in WIN_BOOST),'lib')
                add(('plugins/'+name+'.dll' for name in WIN_PLUGINS),'qt')
            else:
                add(['z.dll','libcrypto-3-x64.dll','libssl-3-x64.dll'],'lib')
        else:
            libraries=components+(['DBus','XcbQpa'] if gui else [])
            if gui and qt=='6':
                libraries+=['Core5Compat','SvgWidgets','OpenGL','OpenGLWidgets']
            add(('lib/libQt'+qt+name+'.so.'+qt for name in libraries),'qt')
            if gui:
                add(('plugins/'+name+'.so' for name in ELF_PLUGINS),'qt')
                add(('lib/'+name for name in ELF_GUI),'lib')
            if qt=='6':
                add(['plugins/tls/libqopensslbackend.so'],'qt')
            add(('lib/'+name for name in ELF_TLS),'lib')
            if core22:
                add(('lib/'+name for name,row in core22_files().items() if gui or row['portal']),'lib')
        add(['THIRD-PARTY-NOTICES.txt'],'notices')
    return result


def windows_version(path):
    """Read the fixed part of VERSIONINFO. Never load a tested DLL into the builder."""
    import ctypes as c
    from ctypes import wintypes as w
    lib=c.WinDLL('version',use_last_error=True)
    size=lib.GetFileVersionInfoSizeW
    size.argtypes=[w.LPCWSTR,c.POINTER(w.DWORD)]
    size.restype=w.DWORD
    read=lib.GetFileVersionInfoW
    read.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,c.c_void_p]
    read.restype=w.BOOL
    query=lib.VerQueryValueW
    query.argtypes=[c.c_void_p,w.LPCWSTR,c.POINTER(c.c_void_p),c.POINTER(w.UINT)]
    query.restype=w.BOOL
    n=size(str(path),None)
    require(0<n<=1024**2,'Missing or unexpected file version: '+path.name)
    buf=c.create_string_buffer(n)
    data=c.c_void_p()
    length=w.UINT()
    require(read(str(path),0,n,buf) and query(buf,'\\',c.byref(data),c.byref(length)) and
            length.value>=16,'Missing VERSIONINFO')
    raw=c.cast(data,c.POINTER(w.DWORD))
    require(raw[0]==0xfeef04bd,'Invalid VERSIONINFO')
    return '.'.join(map(str,[raw[2]>>16,raw[2]&0xffff,raw[3]>>16,raw[3]&0xffff]))
