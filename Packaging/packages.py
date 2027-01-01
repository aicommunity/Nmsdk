"""Build-stage CLI. No installer is launched and no resource is fetched."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import struct
import sys

from layout import (HERE,LIMIT,document,digest,load,measure,require,safe_file,sha,validate_names,
                    create,produce,verify_tree,write_new)
from native import VC143_SHA256,check_vc143_file
from native import TARGETS, CHECKS, locations, native_files, windows_version, CORE22_SHA256, check_core22_file
from plans import assess,LAB,PILOT
from release import STYLES, PILOTS, COURSE, version_ok, identity, reviewed, build_tree, build_label, local_identity
from layout import exact_tree
from release import paired_exports
from distribution_identity import inspect_image


def native_format(path,kind,target):
    # Basic format gates. Vendor provenance and dependency closure require independent build evidence.
    with path.open('rb') as f:
        header=f.read(64)
        if kind=='qt-conf':
            require(path.read_bytes().replace(b'\r\n',b'\n').strip()==b'[Paths]\nPrefix=.\nPlugins=plugins',
                    'Unexpected Qt layout')
            return
        if kind=='notices':
            require(len(header)>40,'Missing legal notices')
            return
        if target.startswith('win'):
            require(len(header)==64 and header[:2]==b'MZ','Expected PE')
            f.seek(struct.unpack_from('<I',header,60)[0])
            require(f.read(6)==b'PE\0\0\x64\x86','Expected Windows x64')
        else:
            require(header[:6]==b'\x7fELF\x02\x01' and header[18:20]==b'\x3e\x00','Expected Linux x64')
    if kind=='qt' and target.startswith('win'):
        require(sys.platform=='win32' and windows_version(path)==TARGETS[target][1]+'.0',
                'Different Qt patch version: '+path.name)
    if kind=='program':
        # A positive hit blocks intake. Absence of strings is not proof of a public binary.
        with path.open('rb') as f:
            tail=b''
            for chunk in iter(lambda:f.read(1024*1024),b''):
                text=(tail+chunk).lower().replace(b'\x00',b'')
                require(not re.search(rb'time[ _-]?(?:learn|train)|develop_uni',text),'Non-public build: '+path.name)
                # A public simulation must not write an internal trainer trace on a developer's desktop.
                require(not re.search(rb'[a-z]:[\\/]users[\\/]|delta[tw]\.txt',text),
                        'User profile path or internal STDP trace in '+path.name)
                tail=chunk[-128:]


def proposal(frozen,target,version,core22=False,vc143=False):
    require(target in TARGETS and version_ok(version),'Expected ABI and canonical version')
    files={}
    def add(part,base,src,dest,size=None,hash_=None,kind='data'):
        require(dest not in files,'Target collision')
        files[dest]={'part':part,'root':base,'path':src,'kind':kind,'size':size,'sha256':hash_,
                     'executable':kind in ('program','setup')}
    gui,portal,devgui,course=locations(target)
    table={}
    for root,path,size,hash_ in frozen['files']:
        # The structural catalog explicitly pins one zero-byte historical description.
        legacy=(path=='Bin/Configs/SpikeSamples/Classifier/SpikeIrisClassifier/Description.rtf'
                and size==0 and hash_==digest(b''))
        trial=vc143 and root=='trialLicense' and path=='license.txt'
        require((trial or root in {'source','assets','addon','builder'}) and sha(hash_) and (legacy or 0<size<=LIMIT),
                'Invalid frozen input')
        table[path]=(size,hash_)
        if root=='assets':
            if path in PILOTS:
                continue
            if path.startswith(STYLES):
                for part,directory in [('base',gui),('developer',devgui)]:
                    add(part,root,path,directory+'Styles/'+path[len(STYLES):],size,hash_)
            else:
                require(path.startswith('Bin/'),'Unapproved public asset')
                add('base',root,path,path,size,hash_)
        elif trial or (root=='source' and path=='license.txt'):
            add('base',root,path,path,size,hash_)
        elif root=='builder':
            require(path in {'Developer/README.md','Developer/CMakeLists.txt'},'Unapproved template')
            add('developer',root,path,COURSE+Path(path).name,size,hash_)
        else:
            require(path.startswith(COURSE),'Developer source outside approved sample')
            add('developer',root,path,path,size,hash_)
    add('developer','identity','SourceVersion.json',COURSE+'SourceVersion.json',kind='identity')
    for name in PILOT:
        src=LAB+'References/'+name if name=='Fig5.dat' else 'App/ResearchPortal/data/'+name
        size,hash_=table.get(src,[None,None])
        require(sha(hash_) and size>0,'Missing portal data pin')
        add('base','assets',src,portal+'data/'+name,size,hash_)
    for dest,(part,kind) in native_files(target,core22,vc143).items():
        if kind=='program':
            root='baseBuild' if part=='base' else 'developerBuild'
            prefix='runtime/' if dest.startswith((gui,devgui)) else 'portal/'
            add(part,root,prefix+'Release/'+Path(dest).name,dest,kind=kind)
        else:
            add(part,'native',dest,dest,kind=kind)
    validate_names(files)
    return {'schema':1,'target':target,'version':version,'qt':TARGETS[target][1],
            'sourceLock':digest(document(frozen)),'files':files,'checks':dict.fromkeys(sorted(CHECKS))}


def binding(plan):
    return digest(document({k:v for k,v in plan.items() if k!='checks'}))


def check_plan(plan,expected,roots,proof,local=False):
    require(set(plan)==set(expected) and set(plan['files'])==set(expected['files']) and
            set(plan['checks'])==CHECKS,'Unexpected plan contents')
    reviewed=binding(plan)
    if local:
        require(expected.get('scope')=='local-test' and plan.get('scope')=='local-test'
                and all(v is None for v in plan['checks'].values()) and proof is None,
                'Local tests cannot accept release checks')
    else:
        require('scope' not in plan and proof is not None,'Missing release evidence')
    for key in (() if local else CHECKS):
        evidence=safe_file(proof,key+'.json')
        require(sha(plan['checks'][key]) and measure(evidence)[1]==plan['checks'][key],
                'Missing or changed review evidence: '+key)
        item=load(evidence)
        require(item.get('check')==key and item.get('accepted') is True and item.get('binding')==reviewed
                and sha(item.get('reportSha256')),'Wrong evidence or failed review: '+key)
        report=safe_file(proof,key+'.report')
        size,observed=measure(report)
        require(size>0 and observed==item['reportSha256'],'Missing report or changed facts: '+key)
    for name,item in expected['files'].items():
        actual=plan['files'][name]
        if item['root'] in ('native','baseBuild','developerBuild'):
            require(sha(actual['sha256']) and type(actual['size']) is int and 0<actual['size']<=LIMIT,
                    'Unreviewed native file: '+name)
            require((item['size'],item['sha256'])==(actual['size'],actual['sha256']),
                    'Native file differs from approved plan: '+name)
    expected['checks']=plan['checks']
    require(document(expected)==document(plan),'Changed plan or source list')
    for name,item in plan['files'].items():
        path=safe_file(roots[item['root']],item['path'])
        require(measure(path)==(item['size'],item['sha256']),'Input digest: '+name)
        if item['root'] in ('native','baseBuild','developerBuild'):
            native_format(path,item['kind'],plan['target'])
    # The same basename on the shared child search path must resolve to identical bytes.
    modules={}
    for name,item in plan['files'].items():
        if item['kind'] in ('qt','lib'):
            key=Path(name).name
            if key in ('libssl.so','libcrypto.so'):
                key+='.3'
            require(modules.setdefault(key,item['sha256'])==item['sha256'],'Mixed runtime: '+name)
        if item['kind']=='notices' and not local:
            notice=safe_file(roots[item['root']],item['path']).read_bytes()
            require(b'Technical local-test inventory' not in notice,'Unapproved local-test notices')


def program_identity(path,item,version,snapshot):
    profile={'baseBuild':'standard','developerBuild':'developer','native':'installer'}[item['root']]
    require(item['kind']==('setup' if profile=='installer' else 'program'),'Unexpected executable kind')
    info=inspect_image(path,path.stem,profile,version,snapshot)
    return info['bytes'],info['sha256']


def prepare(args,lock,target,version):
    require(sha(args.snapshot_sha256),'Provide the reviewed source archive SHA-256 for all executables')
    require(all((args.source,args.base_build,args.developer_build,args.native,args.identity)),
            'Provide source, both builds, native runtime and release identity')
    roots=dict(source=args.source.resolve(),builder=HERE,baseBuild=args.base_build.absolute(),
               developerBuild=args.developer_build.absolute(),native=args.native.absolute(),
               identity=args.identity.absolute())
    roots['assets']=build_tree(roots['baseBuild'],roots['source'],False,args.local_test)
    roots['addon']=build_tree(roots['developerBuild'],roots['source'],True,args.local_test)
    checked=paired_exports(roots,args.local_test,args.export_version,args.export_records)
    label=build_label(roots,version,args.local_test)
    frozen,module,names=reviewed(roots,lock)
    assess(roots,frozen)
    draft=proposal(frozen,target,version,args.core22,args.vc143)
    draft['snapshotSha256']=args.snapshot_sha256
    if args.vc143:
        draft['vc143']=VC143_SHA256
    if args.core22:
        draft['core22']=CORE22_SHA256
    exact_tree(roots['native'],[n for n,item in draft['files'].items() if item['root']=='native'])
    if args.local_test:
        size,stamp=local_identity(roots['source'],roots['identity'],version,lock,label,args.action=='template')
        draft.update(scope='local-test',applicationLabel=label)
        if checked:
            draft['checkedExports']=checked
    else:
        size,stamp=identity(roots['source'],roots['identity'],version,lock)
    draft['files'][COURSE+'SourceVersion.json'].update(size=size,sha256=stamp)
    for name,item in draft['files'].items():
        if item['root'] in ('native','baseBuild','developerBuild'):
            local=safe_file(roots[item['root']],item['path'])
            native_format(local,item['kind'],target)
            module.binary(local,names)
            if item['kind'] in ('program','setup'):
                item['size'],item['sha256']=program_identity(local,item,version,args.snapshot_sha256)
            else:
                item['size'],item['sha256']=measure(local)
            if args.core22:
                check_core22_file(name,item['size'],item['sha256'])
            if args.vc143:
                check_vc143_file(name,item['size'],item['sha256'])
            require(0<item['size']<=LIMIT,'Invalid binary size')
    gui,_,addon,_=locations(target)
    ext='.exe' if target.startswith('win') else ''
    for name in ('NeuroModeler','NeuroModelerConsole'):
        require(draft['files'][gui+name+ext]['sha256']!=draft['files'][addon+name+ext]['sha256'],
                'Developer and standard builds must be distinct')
    return draft,roots


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['template','build','verify','tree'])
    parser.add_argument('--plan',type=Path,required=True,help='new draft for template, externally approved file otherwise')
    parser.add_argument('--target',choices=TARGETS)
    parser.add_argument('--version')
    for key in ('source','base-build','developer-build','native','identity','evidence','directory'):
        parser.add_argument('--'+key,type=Path)
    parser.add_argument('--snapshot-sha256',help='reviewed SHA-256 of the common source archive')
    parser.add_argument('--approved-sha256',help='trusted SHA-256 of exact reviewed plan bytes')
    parser.add_argument('--developer',action='store_true',help='tree includes the additional Developer files')
    parser.add_argument('--local-test',action='store_true',help='Test medium only. No release authorization.')
    parser.add_argument('--vc143',action='store_true',help='Local Windows Qt 5 trial with pinned VS 2022 libraries')
    parser.add_argument('--core22',action='store_true',help='Local Linux Qt 6 trial with pinned supplementary libraries')
    parser.add_argument('--export-records',type=Path,help='Separate records and licence for Windows trial builds')
    parser.add_argument('--export-version',help='local independent build reports, for example version03')
    args=parser.parse_args()
    require(args.export_records is None or args.vc143,'External Windows records require VC143')
    require(not args.vc143 or args.local_test,'VC143 additions are only for local tests')
    require(not args.core22 or args.local_test,'Core 22 additions are only for local tests')
    if args.local_test:
        print('LOCAL TEST ONLY. No release checks are accepted. Do not distribute.',file=sys.stderr)
        require(args.evidence is None and args.source,'Local test requires source and no acceptance evidence')
    lock=load(HERE/'Inputs.json')
    if args.action=='template':
        require(args.version and args.target,'Template needs target and version')
        if any((args.source,args.base_build,args.developer_build,args.native,args.identity)):
            draft,_=prepare(args,lock,args.target,args.version)
            print('Binding',binding(draft))
        else:
            draft=proposal(lock,args.target,args.version)
            print('Illustrative layout only, no binary or release approval')
        write_new(args.plan,json.dumps(draft,indent=2,ensure_ascii=False,sort_keys=True).encode()+b'\n')
        print(Counter(f['part'] for f in draft['files'].values()))
        return
    require(args.directory and (args.local_test or args.evidence),'Missing proof or directory')
    require(sha(args.approved_sha256) and measure(args.plan)[1]==args.approved_sha256,'Plan is not approved')
    plan=load(args.plan)
    require((plan.get('scope')=='local-test')==args.local_test,'Incorrect plan scope')
    require((not args.target or args.target==plan['target']) and (not args.version or args.version==plan['version']),
            'Different selected release')
    expected,roots=prepare(args,lock,plan['target'],plan['version'])
    check_plan(plan,expected,roots,args.evidence,args.local_test)
    if args.action=='tree':
        verify_tree(plan,args.directory,args.developer)
        print('Verified program tree')
    else:
        result=(create(plan,roots,args.directory) if args.action=='build'
                else produce(plan,roots,args.directory,False))
        if args.local_test:
            result.update(scope='local-test',testSequence=plan['version'],applicationLabel=plan['applicationLabel'],
                          checks=plan['checks'],releaseAuthorized=False)
        sys.stdout.buffer.write(document(result))


if __name__=='__main__':
    main()
