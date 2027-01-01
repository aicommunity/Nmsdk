"""Create the release-only assets in a dedicated build directory. Never modifies the checkout."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
POLICY = HERE / 'public_inputs.json'
CORE = 'Libraries/Nmsdk-PulseLib/Core/'
GUIDE = 'Bin/Help/ru/components/'
NAMES = 'Bin/ClDesc/PulseLibrary/Naming.json'
SCRIPT = 'App/ResearchPortal/web/components.js'
DOCS = ['ComponentGuide.json', 'properties.json']
COURSE = 'Developer/PulseExample/'
GUARD = b'#ifndef NMSDK_PUBLIC_PROFILE'
COUNT = {'windows':324, 'linux':321}


def need(test, message):
    if not test:
        raise ValueError(message)


def read_json(blob):
    def one(items):
        need(len(dict(items)) == len(items), 'Duplicate JSON member')
        return dict(items)
    return json.loads(blob, object_pairs_hook=one, parse_constant=lambda _: need(False, 'JSON number'))


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()


def digest(blob):
    return sha256(blob).hexdigest()


def content_id(path, blob):
    # Checkout line endings may differ. The delivery stage records exact target bytes separately.
    if Path(path).suffix.lower() not in {'.png','.jpg','.rtf','.dat','.bmp','.ico','.gif'}:
        blob=blob.replace(b'\r\n',b'\n')
    return digest(blob)


def safe(path):
    need(path and '\\' not in path and ':' not in path and all(
        part and not part.startswith('.') and part == part.strip(' .') for part in path.split('/')),
        'Invalid public resource path')
    return path


def regular(path, folder=False):
    mode=path.lstat()
    need(not getattr(mode,'st_file_attributes',0)&0x400 and
         (stat.S_ISDIR(mode.st_mode) if folder else stat.S_ISREG(mode.st_mode)),'Unexpected link or file kind')


def verified_file(base, path):
    parts=safe(path).split('/')
    for i,part in enumerate(parts):
        base=base/part
        regular(base,i!=len(parts)-1)
    return base


def read_policy():
    p=read_json(POLICY.read_bytes())
    need(set(p)=={'schema','classes','names','pulse','assets','inputs','properties','registration','code'} and
         p['schema']==1 and len(p['classes'])==COUNT['windows'] and
         sum(key[2] is True for key in p['classes'])==COUNT['linux'],'Invalid profile')
    need(len({name for lib,name,linux in p['classes']})==COUNT['windows'],'Duplicate class')
    need(len(p['pulse'])==len(set(p['pulse'])) and all(
        re.fullmatch(r'[a-zA-Z0-9_]+\.cpp',x) for x in p['pulse']),'Invalid list of translation units')
    return p


def check_guards(policy, read):
    # The unselected blocks stay in their original files. No such block enters the asset tree.
    names=set()
    for file in ('NPulseLibrary.h','NPulseLibrary.cpp'):
        data=read(CORE+file).replace(b'\r\n',b'\n')
        need(data.count(GUARD)==1,'Required registration guard missing')
        before,tail=data.split(GUARD+b'\n')
        removed,end,after=tail.partition(b'#endif\n')
        need(end and digest(before+after)==policy['registration'][file],'Changed public registrations')
        if file.endswith('.h'):
            names.update(re.findall(rb'#include "(\w+)\.h"',removed))
            need(len(names)==3,'Registration headers changed')
        else:
            need(set(re.findall(rb'UploadClass\("(\w+)"',removed))==names,'Registration block changed')
    need(all(name.decode()+'.cpp' not in policy['pulse'] for name in names),'Unapproved unit')
    need(not {s.encode() for _,s,_ in policy['classes']} & names,'Disallowed registration')
    return names


def check_units(policy, read, names, developer):
    units=policy['code']
    required={'Libraries/Libraries.cpp'}
    if developer:
        required.update(COURSE+name for name in ('Factory.cpp','Factory.h','DeveloperLibrary.h',
                                                  'NCoursePulse.h','PulseShape.h'))
    need(required <= set(units),'Unchecked library registration')
    need({CORE+name for name in policy['pulse'] if name!='NPulseLibrary.cpp'} <= set(units),
         'Unchecked compilation unit')
    for path,signature in units.items():
        if path.startswith(COURSE) and not developer:
            continue
        data=read(path)
        need(content_id(path,data)==signature and not forbidden(data,names),'Unreviewed registration or component code')


def dictionaries(policy, read):
    expected=[(k,v) for k,v,_ in policy['classes']]
    outputs={}
    source=read_json(read(NAMES))
    need(set(policy['names'])<={key for _,key in expected},'Unknown palette key')
    outputs[NAMES]=canonical({key:source[key] for key in policy['names']})+b'\n'
    script=read(SCRIPT).replace(b'\r\n',b'\n')
    for f in DOCS:
        path=GUIDE+f
        book=read_json(read(path))
        prior=digest(canonical(book)).encode()
        entries=book['components']
        names={(x['library'],x['registered']):x for x in entries}
        need(len(entries)==len(names),'Duplicate help entry')
        book['components']=[names[key] for key in expected]
        if f==DOCS[0]:
            need({x['family'] for x in book['components']}==set(book['families']),'Stale component group')
            need(all(x['windows'] is True and x['linux'] is k[2] for k,x in zip(policy['classes'],book['components'])),
                 'Unexpected platform mapping')
        else:
            need(sum(len(row['properties']) for row in book['components'])==policy['properties'],
                 'Changed property mappings')
        outputs[path]=canonical(book)+b'\n'
        approved=digest(canonical(book)).encode()
        need(script.count(prior)==1,'Component reader and source dictionary disagree')
        script=script.replace(prior,approved)
    outputs[SCRIPT]=script
    return outputs


def verify_qrc(path, data, allowed):
    for entry in ET.fromstring(data).iter('file'):
        name=entry.text
        need(name and not name.startswith('/') and '\\' not in name and ':' not in name,'Absolute qrc dependency')
        parts=list(PurePosixPath(path).parent.parts)
        for part in name.split('/'):
            if part=='..':
                need(parts,'Escaping resource reference')
                parts.pop()
            else:
                parts.append(safe(part))
        need('/'.join(parts) in allowed,'Missing public qrc dependency')


def forbidden(raw, names):
    return any(s in raw or s.decode('ascii').encode('utf-16-le') in raw for s in names)


def assets(source,policy,names,developer):
    def read(path):
        data=verified_file(source,path).read_bytes()
        expected=policy['inputs'].get(path,policy['assets'].get(path))
        need(content_id(path,data)==expected,'Source review required for '+path)
        return data

    generated=dictionaries(policy,read)
    active={k for k in policy['assets'] if developer or not k.startswith(COURSE)}
    need(set(generated)<=active,'Incomplete public inputs')
    for path in sorted(active):
        data=generated[path] if path in generated else read(path)
        need(content_id(path,data)==policy['assets'][path],'Different public content for '+path)
        if path.endswith('.qrc'):
            verify_qrc(path,data,active)
        need(not forbidden(data,names),'Unapproved name in a public asset')
        yield path,data


def exact_tree(base,expected):
    regular(base,True)
    allowed=set(expected)
    folders={p.as_posix() for f in expected for p in PurePosixPath(f).parents}
    def visit(path):
        for p in path.iterdir():
            key=p.relative_to(base).as_posix()
            if key in folders:
                regular(p,True)
                visit(p)
            else:
                need(key in allowed,'Unexpected staged file')
                regular(p)
                allowed.remove(key)
    visit(base)
    need(not allowed,'Missing staged resource')


def stage(source,target,policy,names,developer,verify=False):
    expected=[k for k in policy['assets'] if developer or not k.startswith(COURSE)]
    if not target.exists():
        need(not verify,'Missing resource tree')
        with TemporaryDirectory(prefix='profile-',dir=target.parent) as tmp:
            out=Path(tmp)/'Assets'
            for path,data in assets(source,policy,names,developer):
                f=out/safe(path)
                f.parent.mkdir(parents=True,exist_ok=True)
                f.write_bytes(data)
            exact_tree(out,expected)
            need(not target.exists(),'Concurrent resource creation')
            out.rename(target)
    else:
        exact_tree(target,expected)
        for path,data in assets(source,policy,names,developer):
            need((target/path).read_bytes()==data,'Stale public tree. Use a fresh build directory.')
    print('Public resources:',len(expected),'files,',len(policy['classes']),'component descriptions,',
          policy['properties'],'property bindings')


def binary(path, names):
    regular(path)
    need(path.stat().st_size>0,'Missing executable image')
    with path.open('rb') as stream:
        tail=b''
        for part in iter(lambda:stream.read(2*1024**2),b''):
            block=tail+part
            need(not forbidden(block,names),'Unapproved reference in '+path.name)
            tail=block[-256:]


def deployed(assets,runtime,portal,policy):
    for prefix,folder in [('Bin/Help/',runtime.parent/'Help'),('Bin/WatchPresets/',runtime/'WatchPresets'),
                          ('Bin/WatchTemplates/',runtime/'WatchTemplates'),('Rdk/GUI/Qt/Styles/',runtime/'Styles')]:
        names=[k[len(prefix):] for k in policy['assets'] if k.startswith(prefix)]
        exact_tree(folder,names)
        for k in names:
            need((folder/k).read_bytes()==(assets/prefix/k).read_bytes(),'Stale application resources')
    data={'Fig5.dat':'Bin/Configs/NeuronLab/References/Fig5.dat',
          'Fig5.json':'App/ResearchPortal/data/Fig5.json','Iris2022.json':'App/ResearchPortal/data/Iris2022.json'}
    exact_tree(portal/'data',data)
    for k,path in data.items():
        need((portal/'data'/k).read_bytes()==(assets/path).read_bytes(),'Stale portal data')


def handoff(target,policy):
    # Only the shared runtime data. Never copy the staging tree wholesale.
    selected={k for k in policy['assets'] if k.startswith('Bin/')}
    selected.update(('App/ResearchPortal/data/Fig5.json','App/ResearchPortal/data/Iris2022.json'))
    rows=[]
    for path in sorted(selected):
        data=verified_file(target,path).read_bytes()
        need(content_id(path,data)==policy['assets'][path],'Stale payload input')
        rows.append([path,len(data),digest(data)])
    return {'schema':1,'policySha256':digest(POLICY.read_bytes()),'files':rows}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',required=True,type=Path)
    parser.add_argument('--assets',required=True,type=Path)
    parser.add_argument('--developer',action='store_true')
    parser.add_argument('--verify',action='store_true')
    parser.add_argument('--image',type=Path,action='append',default=[])
    parser.add_argument('--runtime',type=Path)
    parser.add_argument('--portal',type=Path)
    parser.add_argument('--manifest',type=Path,help='optional new build-side payload list outside Assets')
    args=parser.parse_args()
    source=args.source.resolve(strict=True)
    target=args.assets.absolute()
    need(not target.resolve().is_relative_to(source) and target.name=='Assets',
         'Public resources require a separate build directory')
    policy=read_policy()
    names=check_guards(policy,lambda path:verified_file(source,path).read_bytes())
    check_units(policy,lambda path:verified_file(source,path).read_bytes(),names,args.developer)
    stage(source,target,policy,names,args.developer,args.verify)
    if args.runtime or args.portal:
        need(args.runtime and args.portal,'Provide both deployment trees')
        deployed(target,args.runtime,args.portal,policy)
    for image in args.image:
        binary(image,names)
    if args.image:
        print('Public images:',len(args.image))
    if args.manifest:
        name=args.manifest
        need(not name.resolve().is_relative_to(target.resolve()) and not name.resolve().is_relative_to(source),
             'Store evidence separately')
        payload=handoff(target,policy)
        with name.open('xb') as f:
            f.write(canonical(payload)+b'\n')


if __name__=='__main__':
    main()
