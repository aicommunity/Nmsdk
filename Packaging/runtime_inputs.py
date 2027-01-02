"""Build-side local runtime inputs and source texts. No download, installation or release approval."""
import argparse
from pathlib import Path
import re
import shutil
import sys
import tempfile
from layout import document,digest,measure,load,ordinary,require,safe_file,write_new,exact_tree
from native import VC143_SHA256,check_vc143_file
from native import TARGETS,locations,native_files,WIN_CRT,CORE22_SHA256,core22_files,check_core22_file
from packages import native_format

QT_CONF=b'[Paths]\nPrefix=.\nPlugins=plugins\n'
COMMON={'GPL-3':'8ceb4b9ee5adedde47b31e975c1d90c73ad27b6b165a1dcd80c7c545eb65b903',
        'LGPL-3':'da7eabb7bafdf7d3ae5e9f223aa5bdc1eece45ac569dc21b3b037520b4464768'}
QT_HEADERS=('QtCore/qglobal.h','QtNetwork/qabstractnetworkcache.h','QtGui/qabstracttextdocumentlayout.h',
    'QtWidgets/qabstractbutton.h','QtSerialPort/qserialport.h','QtSql/qsqldatabase.h',
    'QtSvg/qgraphicssvgitem.h','QtCharts/qchart.h','QtXml/qdom.h')


def pinned_text(f):
    data=f.read_bytes()
    require(len(data)>80 and b'\0' not in data,'Invalid notice text: '+f.name)
    data.decode('utf-8-sig')
    return data


def linux_file(a,rel):
    oslib=Path('lib/x86_64-linux-gnu')
    if rel.startswith('plugins/'):
        key=oslib/('qt'+a.qt_major)/rel
    else:
        key=oslib/rel.removeprefix('lib/')
        if key.name in ('libssl.so','libcrypto.so'):
            key=key.with_name(key.name+'.3')
    # Only the two Qt6 modules supplied in a private SDK may replace a system module.
    use_sdk=key.name in ('libQt6Charts.so.6','libQt6Core5Compat.so.6') and a.sdk and (a.sdk/key).is_file()
    base=a.sdk if use_sdk else Path('/usr')
    path=(base/key).resolve(strict=True)
    require(path.is_relative_to(base.resolve()),'Library outside approved root: '+rel)
    return ('qt-sdk/' if use_sdk else 'os/')+path.relative_to(base.resolve()).as_posix(),path


def linux_texts(a,gui):
    q=a.qt_major
    names=[('libqt5core5a' if q=='5' else 'libqt6core6'),'libssl3','zlib1g','nlohmann-json3-dev']
    if gui:
        names+=['libqt'+q+key+q for key in ('serialport','charts','svg')]
        names+=['libqt'+q+'sql'+q+'-sqlite','libboost-program-options1.74.0','libboost-thread1.74.0',
                'libboost-filesystem1.74.0','libgoogle-glog0v5','libgflags2.2','libunwind8','libcurl4']
        if q=='6':
            names+=['libqt6core5compat6','libqt6svgwidgets6','qt6-qpa-plugins']
    if a.core22:
        extra={row['pkg'] for row in core22_files().values() if gui or row['portal']}
        names+=sorted(extra.difference(names))
    for name in names:
        key=Path('share/doc')/name/'copyright'
        use_sdk=name in ('libqt6charts6','libqt6core5compat6','nlohmann-json3-dev') and a.sdk and (a.sdk/key).is_file()
        base=a.sdk if use_sdk else Path('/usr')
        path=(base/key).resolve(strict=True)
        require(path.is_relative_to(base.resolve()),'Unreviewed source '+name)
        yield ('qt-sdk/' if use_sdk else 'os/')+key.as_posix(),pinned_text(path)
    for name in ('Apache-2.0','LGPL-2.1','GPL-2'):
        yield 'os/share/common-licenses/'+name,pinned_text(Path('/usr/share/common-licenses')/name)


def windows_texts(a,gui):
    for header in QT_HEADERS if gui else QT_HEADERS[:2]:
        body=pinned_text(safe_file(a.qt,'include/'+header))
        block=re.search(rb'/\*[^/]*?.*?\$QT_BEGIN_LICENSE:.*?\$QT_END_LICENSE\$.*?\*/',body,re.S)
        require(block and len(block[0])<6000,'Check Qt header '+header)
        yield 'Qt-5.15.2/include/'+header+' (license notice)',block[0]
    for name in ('glog','gflags','curl','boost-atomic','boost-chrono','boost-container',
                 'boost-date-time','boost-filesystem','boost-program-options','boost-thread','eigen3') if gui else ('openssl',):
        base=a.external if name=='openssl' else a.local
        path='share/'+name+'/copyright'
        yield 'vcpkg/'+path,pinned_text(safe_file(base,path))
    for root,name in [(a.local,'zlib'),(a.external,'nlohmann-json')]:
        path='share/'+name+'/copyright'
        yield 'vcpkg/'+path,pinned_text(safe_file(root,path))
    yield 'VisualStudio/Licenses/1033/Redist.txt (vendor reference only)',pinned_text(safe_file(a.msdocs,'Redist.txt'))


def notices(a,gui,labels):
    source=windows_texts if a.windows else linux_texts
    content=list(source(a,gui))
    for name,expected in COMMON.items():
        data=pinned_text(safe_file(a.common,name))
        require(digest(data)==expected,'Changed GNU text')
        content.append(('common-licenses/'+name,data))
    notes=[b'THIRD-PARTY-NOTICES\n',
           b'Technical local-test inventory. Incomplete. Not reviewed for distribution.\n',
           b'Original notices and referenced license texts follow. No license selection is made.\n']
    if a.windows:
        notes.append(b'Qt header notices are excerpts. Full binary attribution, Microsoft runtime terms,\n'
                     b'graphics fallback components and embedded libraries require separate review.\n')
    notes.append(('\nFiles in this directory group\n'+'\n'.join(sorted(labels))+'\n').encode())
    stamps={}
    included={}
    for path,body in content:
        key=digest(body)
        stamps[path]=key
        included.setdefault(key,[]).append((path,body))
    for key,rows in included.items():
        notes.append(('\n'+'-'*70+'\n'+'\n'.join(k for k,_ in rows)+'\nSHA-256 '+key+'\n\n').encode())
        notes.extend((rows[0][1],b'\n'))
    return b''.join(notes),stamps


def describe(a):
    a.windows=a.target.startswith('win')
    a.qt_major=TARGETS[a.target][1][0]
    require(a.windows==(sys.platform=='win32'),'Run on target platform')
    if a.windows:
        require(all((a.local,a.external,a.qt,a.crt,a.msdocs,a.common)),'Missing selected SDK inputs')
    else:
        a.common=Path('/usr/share/common-licenses')
    report=dict(schema=1,scope='local-test',target=a.target,releaseAuthorized=False,
                files={},texts={},gaps=['distributionReview','unlistedEmbeddedCode','dependenciesOnCleanHost',
                                       'providerTerms','staticAndDynamicDependencyReview'])
    if a.windows:
        report['gaps']+=['qtBinaryAttribution','graphicsFallbacks','msvcRuntimeSelection']
    sources={}
    def add(name,origin,src):
        if isinstance(src,bytes):
            length,stamp=len(src),digest(src)
        else:
            ordinary(src)
            length,stamp=measure(src)
            native_format(src,table[name][1],a.target)
            if a.core22:
                check_core22_file(name,length,stamp)
            if a.vc143:
                check_vc143_file(name,length,stamp)
        require(name not in sources and length>0,'Invalid source')
        sources[name]=src
        report['files'][name]=dict(origin=origin,size=length,sha256=stamp)
    table=native_files(a.target,a.core22,a.vc143)
    if a.vc143:
        report['vc143']=VC143_SHA256
    if a.core22:
        report['core22']=CORE22_SHA256
    for i,root in enumerate(locations(a.target)):
        group={name[len(root):]:key for name,(_,key) in table.items() if name.startswith(root)}
        gui=i in (0,2)
        text,pins=notices(a,gui,group)
        report['texts'][root]=pins
        for rel,key in group.items():
            name=root+rel
            if key=='program':
                continue
            if key=='qt-conf':
                add(name,'profile/qt.conf',QT_CONF)
            elif key=='notices':
                add(name,'generated/notices',text)
            elif not a.windows:
                label,path=linux_file(a,rel)
                add(name,label,path)
            elif rel in WIN_CRT:
                add(name,'msvc/x64/'+rel,safe_file(a.crt,rel))
            else:
                release=a.base_build if i<2 else a.developer_build
                sub=('runtime' if gui else 'portal')+'/Release/'+rel
                p=safe_file(release,sub)
                if key=='qt':
                    q=safe_file(a.qt,rel if rel.startswith('plugins/') else 'bin/'+rel)
                    require(measure(q)==measure(p),'Qt deployment differs from selected SDK: '+rel)
                add(name,('base/' if i<2 else 'developer/')+sub,p)
    filename='NeuroModelerSetup'+('.exe' if a.windows else '')
    require(a.setup.name==filename,'Incorrect installer filename')
    add(filename,'setup/'+filename,a.setup)
    require(set(sources)=={path for path,(_,kind) in table.items() if kind!='program'},'Runtime incomplete')
    return report,sources


def write_set(out,report,sources,only_texts):
    require(out.parent.is_dir() and not out.exists() and not out.is_symlink(),'New output directory required')
    with tempfile.TemporaryDirectory(dir=out.parent,prefix='.nm-inputs-') as tmp:
        stage=Path(tmp)/'new'
        expected=[]
        for name,value in sources.items():
            if only_texts and not name.endswith('/THIRD-PARTY-NOTICES.txt'):
                continue
            path=stage/name
            path.parent.mkdir(parents=True,exist_ok=True)
            if isinstance(value,bytes):
                write_new(path,value)
            else:
                shutil.copyfile(value,path)
            record=report['files'][name]
            require(measure(path)==(record['size'],record['sha256']),'Input changed while staging: '+name)
            expected.append(name)
        exact_tree(stage,expected)
        require(not out.exists() and not out.is_symlink(),'Concurrent staging')
        stage.rename(out)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['review','notices','stage'])
    parser.add_argument('--target',choices=TARGETS,required=True)
    for key in ('base-build','developer-build','setup','lock'):
        parser.add_argument('--'+key,type=Path,required=True)
    for key in ('out','qt','sdk','common','local','external','crt','msdocs'):
        parser.add_argument('--'+key,type=Path)
    parser.add_argument('--vc143',action='store_true',help='Use the pinned Windows VS 2022 trial set')
    parser.add_argument('--core22',action='store_true',help='Use the pinned Ubuntu Core 22 trial set')
    parser.add_argument('--checked-sha256')
    a=parser.parse_args()
    report,sources=describe(a)
    blob=document(report)
    if a.action=='review':
        write_new(a.lock,blob)
    else:
        require(a.out and digest(blob)==a.checked_sha256 and a.lock.read_bytes()==blob,
                'Runtime sources or technical record changed')
        write_set(a.out,report,sources,a.action=='notices')
    print(a.target,len(sources),'technical inputs, SHA-256',digest(blob),'local-test only')


if __name__=='__main__':
    main()
