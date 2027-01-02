"""Inspect the actual staged inputs. Does not install or start the application."""
from pathlib import Path
import argparse,os,re,subprocess
from layout import measure,require,write_new,document,safe_file,load,exact_tree
from native import VC143_SHA256,check_vc143_file
from native import native_files,TARGETS,locations,CORE22_SHA256,check_core22_file
from packages import native_format


def call(args,env=None):
    return subprocess.check_output(args,env=env,stderr=subprocess.STDOUT,timeout=30).decode('utf-8','replace')


def linux(record,path,folders):
    env=dict(PATH='/usr/bin:/bin',LC_ALL='C')
    if folders:
        env['LD_LIBRARY_PATH']=':'.join(str(f/'lib') for f in folders)
    info=call(['readelf','-d',str(path)],env)
    runtime=re.findall(r'\((?:RUNPATH|RPATH)\).*?\[(.*?)\]',info)
    if folders and record['kind']=='program':
        require(runtime==['$ORIGIN/lib'],'Use only origin-relative runtime: '+path.name)
    record['paths']=runtime
    record['needed']=re.findall(r'\(NEEDED\).*?\[(.*?)\]',info)
    text=call(['/lib64/ld-linux-x86-64.so.2','--list',str(path)],env)
    require('not found' not in text,'Unresolved dependency: '+path.name)
    taken={'system':[],'package':[]}
    for name,loaded in re.findall(r'^\s*([^ \t\n]+) => (.*?) \(0x',text,re.M):
        loaded=Path(loaded).resolve(strict=True)
        candidates=[(base/'lib'/name) for base in folders if (base/'lib'/name).is_file()]
        if candidates:
            require(loaded==candidates[0].resolve(),'Library selected outside first package slot: '+name)
            taken['package'].append(name)
        else:
            require(loaded.is_relative_to(Path('/usr/lib')) or loaded.is_relative_to(Path('/lib')),
                    'Unapproved build path: '+name)
            require(not (folders and name.startswith(('libQt','libssl.','libcrypto.','libz.'))),
                    'Packaged dependency missing: '+name)
            taken['system'].append(name)
    record.update({k:sorted(v) for k,v in taken.items()})


def windows(record,path,folders,dumpbin):
    needed=sorted({s.lower()for s in re.findall(r'(?im)^\s+([a-z0-9._-]+[.]dll)\s*$',
                           call([str(dumpbin),'/nologo','/dependents',str(path)]))})
    record['needed']=needed
    record['package']=[]
    record['system']=[]
    for name in needed:
        if folders and (folders[0]/name).is_file():
            record['package'].append(name)
        else:
            require(not name.startswith(('msvcp','vcruntime','qt5','qt6','libssl','libcrypto','boost_')),
                    'Unresolved private module: '+name)
            require(name.startswith('api-ms-win-') or (Path(os.environ['SystemRoot'])/'System32'/name).is_file(),
                    'Not found in System32: '+name)
            record['system'].append(name)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target',choices=TARGETS,required=True)
    for key in ('base-build','developer-build','native','launcher','out'):
        parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--dumpbin',type=Path)
    parser.add_argument('--require-launcher-profile',action='store_true',
                        help='Reject old desktop or console binaries missing the personal runtime marker')
    parser.add_argument('--launcher-sha256',required=True)
    parser.add_argument('--lock',type=Path,required=True)
    parser.add_argument('--checked-sha256',required=True)
    args=parser.parse_args()
    win=args.target.startswith('win')
    require(measure(args.lock)[1]==args.checked_sha256,'Wrong runtime pin')
    info=load(args.lock)
    require(info['target']==args.target and info['releaseAuthorized'] is False,'Wrong test runtime')
    native=args.native.resolve()
    exact_tree(native,info['files'])
    core22='core22' in info
    if core22:
        require(info['core22']==CORE22_SHA256,'Different Core 22 inventory')
    vc143='vc143' in info
    if vc143:
        require(info['vc143']==VC143_SHA256,'Different VC143 inventory')
    target=native_files(args.target,core22,vc143)
    require(set(info['files'])=={n for n,(_,k) in target.items() if k!='program'},'Wrong runtime inventory')
    roots=locations(args.target)
    launcher='NeuroModelerLauncher'+('.exe' if win else '')
    require(args.launcher.name==launcher and measure(args.launcher)[1]==args.launcher_sha256,'Launcher pin mismatch')
    target[launcher]=('separate','launcher')
    report=dict(schema=1,scope='local-test',target=args.target,releaseAuthorized=False,
                runtimePin=args.checked_sha256,images={})
    for name,(part,kind) in target.items():
        folders=[]
        if kind=='launcher':
            f=args.launcher.resolve()
        elif kind=='setup':
            f=safe_file(native,name)
        else:
            i=next(i for i,root in enumerate(roots)if name.startswith(root))
            folders=[native/roots[i],native/roots[i^1]]
            if kind=='program':
                area=args.base_build if part=='base' else args.developer_build
                sub='runtime/Release/'if i in (0,2)else'portal/Release/'
                f=safe_file(area.resolve(),sub+Path(name).name)
            else:
                f=safe_file(native,name)
        n,h=measure(f)
        if core22:
            check_core22_file(name,n,h)
        if vc143:
            check_vc143_file(name,n,h)
        if kind not in ('launcher','program'):
            old=info['files'][name]
            require((n,h)==(old['size'],old['sha256']),'Input changed: '+name)
        if kind in ('qt-conf','notices'):
            continue
        row=dict(kind=kind,part=part,sha256=h,size=n)
        if kind=='program' and name.startswith('Bin/Platform/'):
            row['hasLauncherMarker']=b'NeuroModeler.Runtime.1' in f.read_bytes()
            if args.require_launcher_profile:
                require(row['hasLauncherMarker'],'Launcher profile marker missing: '+name)
        if win:
            windows(row,f,folders,args.dumpbin)
        else:
            linux(row,f,folders)
        report['images'][name]=row
    report['system']=sorted(set(x for row in report['images'].values() for x in row['system']))
    write_new(args.out,document(report))
    print(len(report['images']),'images checked,',len(report['system']),'system dependencies')
    print(measure(args.out)[1])


if __name__=='__main__':
    main()
