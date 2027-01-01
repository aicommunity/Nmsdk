"""Reviewed build-time source identity, public profile and handoff. No network or VCS."""
import argparse
import configparser
from contextlib import redirect_stdout
import sys
import importlib.util
from pathlib import Path
import re
from layout import (HERE, digest, document, load, measure, ordinary, require, safe_file,
                    safe_path, sha, unique, write_new)

MODULES=('Rdk','Bin','Nmsdk-MotionControlLib','Nmsdk-PulseLib','Rdk-BasicLib','Rdk-CvBasicLib','Rdk-HardwareLib')
ROOTS=('Nmsdk',*MODULES)
PUBLIC='Scripts/Distribution/'
COURSE='Developer/PulseExample/'
STYLES='Rdk/GUI/Qt/Styles/'
PILOTS=('App/ResearchPortal/data/Fig5.json','App/ResearchPortal/data/Iris2022.json')
BINARY={'.png','.jpg','.rtf','.dat','.bmp','.ico','.gif'}


def canonical_hash(path,data):
    if Path(path).suffix.lower() not in BINARY:
        data=data.replace(b'\r\n',b'\n')
    return digest(data)


def version_ok(version):
    return (isinstance(version,str) and re.fullmatch(r'(?:0|[1-9][0-9]{0,9})(?:\.(?:0|[1-9][0-9]{0,9})){2,3}',version)
            is not None and all(int(n)<=0xffffffff for n in version.split('.')))


def source_id(version,modules,policy,materials):
    require(version_ok(version) and type(modules) is dict and set(modules)==set(ROOTS)
            and sha(policy) and sha(materials),'Invalid source record')
    for key in ROOTS:
        ref=modules[key]
        require(isinstance(ref,str) and re.fullmatch('[a-f0-9]{40}|[a-f0-9]{64}',ref)
                and ref!='0'*len(ref),'Missing reviewed revision for '+key)
    # No release plan, installer, archive or generated source identifier feeds back into the identity.
    content=dict(schema=1,version=version,revisions=modules,profileSha256=policy,materialsSha256=materials)
    return document({**content,'sourceRelease':digest(document(content))})


def module_names(src):
    manifest=configparser.ConfigParser(interpolation=None,strict=True)
    ordinary(src/'.gitmodules')
    manifest.read_string((src/'.gitmodules').read_text(encoding='utf-8-sig'))
    paths={key if key in ('Rdk','Bin') else 'Libraries/'+key for key in MODULES}
    require(len(manifest.sections())==len(paths) and {manifest.get(k,'path') for k in manifest.sections()}==paths,
            'Review submodule list')
    for path in sorted(paths):
        folder=src/path
        ordinary(folder,True)
        require(not (folder/'.gitmodules').exists(),'Review nested submodule list')


def identity(src,folder,version,lock,write=False):
    module_names(src)
    inputs=load(safe_file(folder,'versions.json'))
    require(set(inputs)=={'version','revisions'} and inputs['version']==version,'Release version mismatch')
    blob=source_id(version,inputs['revisions'],lock['profileSha256'],digest(document(lock)))
    if write:
        write_new(folder/'SourceVersion.json',blob)
    require(safe_file(folder,'SourceVersion.json').read_bytes()==blob,'Changed release identity')
    return len(blob),digest(blob)


def build_label(roots,version,local):
    require(version_ok(version) and len(version.split('.'))==4,'Four version numbers are required')
    labels=[]
    for key in ('baseBuild','developerBuild'):
        text=safe_file(roots[key],'generated/nmsdk_build_version/NmsdkBuildVersion.cpp').read_text(encoding='utf-8')
        found=re.findall(r'^\s*return "([^"\n]+)";\s*$',text,re.M)
        require(len(found)==1 and len(found[0])<=120,'Unexpected generated version')
        labels.append(found[0])
    require(labels[0]==labels[1],'Different application build versions')
    test_number=version.startswith('0.0.0.')
    label=labels[0]
    if local:
        # A local medium carries a test sequence, never a purported product release.
        require(test_number and int(version.split('.')[-1])>0,'Local test version must be 0.0.0.N, N > 0')
        require(re.fullmatch(r'v?[0-9]+(?:\.[0-9]+){2,3}(?:-[0-9]+-g[a-f0-9]{7,64})?|[a-f0-9]{7,64}',label),
                'Unexpected test build label')
        if label.startswith('0.0.0.'):
            require(label==version,'Mismatched test build counter')
    else:
        require(not test_number and label==version,'Set NMSDK_RELEASE_VERSION in both release builds')
    return label


def local_identity(src,folder,version,lock,label,write=False):
    module_names(src)
    ordinary(folder,True)
    content=dict(schema=1,scope='local-test',testSequence=version,applicationLabel=label,
                 profileSha256=lock['profileSha256'],materialsSha256=digest(document(lock)))
    blob=document(content)
    path=folder/'SourceVersion.json'
    if write and not path.exists():
        write_new(path,blob)
    require(safe_file(folder,'SourceVersion.json').read_bytes()==blob,'Changed local-test source label')
    return len(blob),digest(blob)


def policy_tools(src,lock):
    folder=src/PUBLIC
    for name,value in [('public_profile.py',lock['toolSha256']),('public_inputs.json',lock['profileSha256'])]:
        ordinary(src/'Scripts',True)
        ordinary(folder,True)
        ordinary(folder/name)
        raw=(folder/name).read_bytes()
        require(canonical_hash(name,raw)==value,'Different public review or preparation tool')
    spec=importlib.util.spec_from_file_location('release_profile',folder/'public_profile.py')
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def handoff(rows,source_hash,lock):
    require(set(rows)=={'schema','policySha256','files'} and type(rows['schema']) is int
            and rows['schema']==1 and rows['policySha256']==source_hash,'Different handoff policy')
    expected=[row[1:] for row in lock['files'] if row[0]=='assets' and
              (row[1].startswith('Bin/') or row[1] in PILOTS)]
    require(len(expected)==2350 and rows['files']==sorted(expected),'Different released resource bytes')


def verify_assets(roots,lock,module):
    policy=module.read_policy()
    read=lambda p:module.verified_file(roots['source'],p).read_bytes()
    names=module.check_guards(policy,read)
    module.check_units(policy,read,names,True)
    base,dev=roots['assets'],roots['addon']
    require(base.resolve()!=dev.resolve(),'Two distinct public profiles required')
    source_hash=measure(module.POLICY)[1]
    for folder,developer in [(base,False),(dev,True)]:
        # Reserve stdout for the machine-readable plan, build or verification result.
        with redirect_stdout(sys.stderr):
            module.stage(roots['source'],folder,policy,names,developer,verify=True)
        handoff(module.handoff(folder,policy),source_hash,lock)
    for name in policy['assets']:
        if not name.startswith(COURSE):
            require(measure(base/name)==measure(dev/name),'Different shared public resources: '+name)
    return names


def materialize(roots,lock):
    """Use normalized pins for reviewed sources only. All plans and archives always pin actual bytes."""
    require(lock['schema']==2 and len(lock['files'])==len(lock['pins']),'Unexpected allowlist')
    names=[r[1] for r in lock['files']]
    unique(names,'Duplicate planned input')
    require(set(names)==set(lock['pins']),'Incomplete review pins')
    selected=[]
    for root,path,_,_ in lock['files']:
        require(root in {'source','assets','addon','builder'},'Unexpected input root')
        if root=='source' and path=='license.txt' and 'trialLicense' in roots:
            require(not (roots[root]/path).exists(),'Ambiguous licence source')
            root='trialLicense'
        data=safe_file(roots[root],path).read_bytes()
        require(canonical_hash(path,data)==lock['pins'][path],'Unreviewed source: '+path)
        selected.append([root,path,len(data),digest(data)])
    return {**lock,'files':selected}


def build_tree(root,src,developer,local=False):
    cache=safe_file(root,'CMakeCache.txt').read_text(encoding='utf-8')
    fields=dict(re.findall(r'^([A-Za-z0-9_]+):\w+=(.*)$',cache,re.M))
    kind='developer' if developer else 'standard'
    require(fields.get('NMSDK_PUBLIC_BUILD_KIND')==kind and fields.get('NMSDK_PUBLIC_PROFILE')=='ON'
            and fields.get('NMSDK_DEVELOPER_EXAMPLE')==('ON' if developer else 'OFF')
            and fields.get('NMSDK_PORTAL_NETWORK')=='ON' and fields.get('NMSDK_PUBLIC_TESTS')=='ON'
            and fields.get('NMSDK_USE_WEBENGINE')=='OFF' and fields.get('RDK_LLM_BUILD_EMBEDDED')=='OFF'
            and (Path(fields.get('CMAKE_HOME_DIRECTORY','')).resolve()==src.resolve() or local
                 and Path(fields.get('CMAKE_HOME_DIRECTORY','')).resolve()==(root.parent/'src').resolve())
            and Path(fields.get('CMAKE_CACHEFILE_DIR','')).resolve()==root.resolve(),
            'Unexpected build origin or profile: '+kind)
    require(not root.resolve().is_relative_to(src.resolve()),'Use an out-of-source build')
    return root/'Public/Assets'


def fixture_snapshot(root,developer,revision,records=None):
    """Two independent exports, used only by the explicit local packaging test."""
    src=root.parent/'src'
    ordinary(src,True)
    indexed={}
    windows=records is not None
    evidence=records/('developer' if developer else 'standard') if windows else root.parent
    def rows(name,folder,table):
        for line in safe_file(evidence,name).read_text(encoding='utf-8').splitlines():
            stamp,sep,rel=line.partition('  ')
            require(sep and sha(stamp) and re.fullmatch(r'[A-Za-z0-9._/+ -]+',rel)
                    and all(x not in ('','.','..') for x in rel.split('/')),'Unexpected evidence path')
            file=folder/rel
            ordinary(file)
            require(table.setdefault(rel,stamp)==stamp and measure(file)[1]==stamp,
                    'Different export file: '+rel)
    require(re.fullmatch(r'version[0-9]{2}',revision),'Expected numbered build report')
    rows(revision+'/inputs.sha256',src,indexed)
    if not windows and (root.parent/'reports/supplement.sha256').exists():
        rows('reports/supplement.sha256',src,indexed)
    require({'.gitmodules','CMakeLists.txt','cmake/PublicProfile.cmake','Libraries/Libraries.cpp',
             'Docs/ResearchPortal/PortalAssets.json','Docs/ResearchPortal/PilotData.json'}<=indexed.keys(),
            'Incomplete export evidence')
    binaries={}
    rows(revision+'/native.sha256',root.parent,binaries)
    suffix='.exe' if windows else ''
    programs=('','Console','Portal','Dispatcher','Compute')+(('CourseCompute',) if developer else ())
    required={root.name+'/'+('runtime' if n in ('','Console') else 'portal')+'/Release/NeuroModeler'+n+suffix
              for n in programs}
    require(set(binaries)==required,'Different executable set')
    files={}
    for file in src.rglob('*'):
        if file.is_dir():
            ordinary(file,True)
            continue
        ordinary(file)
        rel=file.relative_to(src).as_posix()
        # Exact per-build pins above remain mandatory even for these reviewed newline variants.
        if rel in {'Docs/GUI/ExperimentCatalog/Results/IrisCompatibility/Iris2022.json',
                   'App/LauncherProfile.h','App/LauncherProfileLayout.h'}:
            require(rel in indexed,'Unpinned alternate newline input')
            files[rel]=canonical_hash(rel,file.read_bytes())
        else:
            files[rel]=indexed[rel] if rel in indexed else measure(file)[1]
    require(set(indexed)<=files.keys(),'Unseen export inputs')
    if windows:
        require(set(indexed)==files.keys(),'Unrecorded Windows source')
    return files,digest(document([indexed,binaries]))


def paired_exports(roots,local,revision=None,records=None):
    if records is not None:
        require(local and revision,'External Windows records require a numbered local test')
        ordinary(records,True)
    builds=[roots[name] for name in ('baseBuild','developerBuild')]
    selected=roots['source'].resolve()
    src=[]
    for root in builds:
        data=safe_file(root,'CMakeCache.txt').read_text(encoding='utf-8')
        matches=re.findall(r'^CMAKE_HOME_DIRECTORY:\w+=(.+)$',data,re.M)
        require(len(matches)==1,'Unknown source tree')
        src.append(Path(matches[0]).resolve(strict=True))
    require(selected in src,'Choose the actual source tree of a checked build')
    if src[0]==src[1]:
        require(revision is None,'Do not specify export records for a shared checkout')
        return None
    directory='build' if records is not None else 'c'
    require(local and all(root.name==directory and (root.parent/'src').resolve()==source
                          for root,source in zip(builds,src)),'Different build roots outside local export test')
    require(revision,'Specify --export-version for the independent export records')
    first,second=[fixture_snapshot(root,bool(i),revision,records) for i,root in enumerate(builds)]
    require(first[0]==second[0],'The two source exports differ')
    if records is not None:
        # New shared snapshots include the licence in both identical inventories.
        # Older Windows exports supplied it only in the records directory.
        if 'license.txt' in first[0]:
            require(not (records/'license.txt').exists(),'Ambiguous licence source')
        else:
            safe_file(records,'license.txt')
            roots['trialLicense']=records
    return dict(report=revision,files=len(first[0]),sha256=digest(document(first[0])),
                standard=first[1],developer=second[1])


def reviewed(roots,lock):
    module=policy_tools(roots['source'],lock)
    actual=materialize(roots,lock)
    names=verify_assets(roots,actual,module)
    for build,assets in [('baseBuild','assets'),('developerBuild','addon')]:
        root=roots[build]
        module.deployed(roots[assets],root/'runtime/Release',root/'portal/Release',module.read_policy())
    return actual,module,names


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--version',required=True)
    parser.add_argument('--identity',type=Path,required=True,help='directory containing reviewed versions.json')
    parser.add_argument('--create',action='store_true',help='write new SourceVersion.json for the selected release')
    args=parser.parse_args()
    lock=load(HERE/'Inputs.json')
    policy_tools(args.source,lock)
    require(version_ok(args.version) and args.version.count('.')==3 and not args.version.startswith('0.0.0.'),
            'This command prepares official source identity only')
    size,stamp=identity(args.source,args.identity,args.version,lock,args.create)
    print('SourceVersion.json',size,stamp)


if __name__=='__main__':
    main()
