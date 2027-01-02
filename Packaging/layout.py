"""Build-only, offline allowlist and byte verification for the versioned program tree."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import stat
import tempfile
import unicodedata
import zipfile


HERE=Path(__file__).resolve().parent
PARTS=('base','developer','bootstrap')
LIMIT=512*1024**2
CHUNK=1024**2
MARKER=re.compile(r'(?i)time[ _-]?(?:learn|train)|develop_uni|unpublished|confidential|(?:^|/)(?:users|history|audit|tests-private|eventslog|statisticlog|experiments|__pycache__)(?:/|$)')
EXCLUDED={'.py','.pyc','.pyo','.dll.config','.pdb','.obj','.map','.bat','.cmd','.ps1','.sh','.log',
          '.zip','.bak','.projecthist','.key','.csr','.pfx','.pem','.cer','.crt','.db','.sqlite','.dmp','.cache'}


def require(ok,why):
    if not ok:
        raise ValueError(why)


def unique(names,why):
    require(len(names)==len(set(names)),why)


def object_pairs(pairs):
    unique([k for k,_ in pairs],'Duplicate JSON key')
    return dict(pairs)


def load(path):
    return json.loads(path.read_bytes(),object_pairs_hook=object_pairs,
                      parse_constant=lambda x: require(False,'Invalid number'))


def document(value):
    return json.dumps(value,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(',',':')).encode()+b'\n'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write_new(path,data):
    with path.open('xb') as f:
        f.write(data)


def safe_path(name):
    require(isinstance(name,str) and 0<len(name)<=206 and unicodedata.normalize('NFC',name)==name and
            not MARKER.search(name) and re.fullmatch(r'[A-Za-z0-9._/-]+',name) and
            Path(name).suffix.lower() not in EXCLUDED,'Forbidden relative path')
    for part in name.split('/'):
        require(part and not part.startswith('.') and part==part.strip(' .') and
                not re.fullmatch(r'(?i)con|prn|aux|nul|(?:com|lpt)[\d¹²³]',part.split('.')[0]),
                'Forbidden path component')
    return name


def ordinary(path,folder=False):
    st=path.lstat()
    require(not (getattr(st,'st_file_attributes',0)&0x400) and
            (stat.S_ISDIR(st.st_mode) if folder else stat.S_ISREG(st.st_mode)),
            'Link or non-regular input: '+path.name)


def safe_file(root,name):
    ordinary(root,True)
    p=root
    parts=safe_path(name).split('/')
    for i,part in enumerate(parts):
        # Windows accepts wrong case. Require the exact spelling from the allowlist on both systems.
        if Path('a')==Path('A'):
            require(any(e.name==part for e in p.iterdir()),'Missing or wrong case: '+name)
        p=p/part
        ordinary(p,i!=len(parts)-1)
    return p


def sha(value):
    return isinstance(value,str) and re.fullmatch('[a-f0-9]{64}',value) is not None and value!='0'*64


def measure(path):
    h=hashlib.sha256()
    n=0
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(CHUNK),b''):
            n+=len(chunk)
            h.update(chunk)
    return n,h.hexdigest()


def validate_names(items):
    names=[safe_path(n).casefold() for n in items]
    unique(names,'Duplicate destination including case')
    prefixes={}
    for path in items:
        parts=path.split('/')
        for length in range(1,len(parts)):
            prefix='/'.join(parts[:length])
            require(prefixes.setdefault(prefix.lower(),prefix)==prefix,'Inconsistent directory spelling')
    keys=set(names)
    for name in names:
        parts=name.split('/')
        require(not any('/'.join(parts[:k]) in keys for k in range(1,len(parts))),'File/directory collision')


class Writer:
    """One deterministic ZIP stream for creation and verification. No seeking, clock or host metadata."""
    def __init__(self,file=None):
        self.digest=hashlib.sha256()
        self.length=0
        self.file=file

    def write(self,data):
        n=len(data)
        self.digest.update(data)
        self.length+=n
        if self.file:
            require(self.file.write(data)==n,'Short archive write')
        return n

    def flush(self):
        if self.file:
            self.file.flush()


def checked_chunks(source,expected):
    total=0
    hash_=hashlib.sha256()
    with source.open('rb') as f:
        for data in iter(lambda:f.read(CHUNK),b''):
            total+=len(data)
            require(total<=expected['size'],'Oversized input: '+source.name)
            hash_.update(data)
            yield data
    require(total==expected['size'] and hash_.hexdigest()==expected['sha256'],'Changed input: '+source.name)


def zip_stream(items,file=None):
    stream=Writer(file)
    with zipfile.ZipFile(stream,'w',compression=zipfile.ZIP_STORED,allowZip64=False) as archive:
        for name,(source,expected) in sorted(items.items()):
            info=zipfile.ZipInfo(name,(1980,1,1,0,0,0))
            info.create_system=3
            info.external_attr=(0o100755 if expected.get('executable') else 0o100644)<<16
            info.file_size=expected['size']
            with archive.open(info,'w') as dst:
                if isinstance(source,bytes):
                    dst.write(source)
                else:
                    for part in checked_chunks(source,expected):
                        dst.write(part)
    return {'size':stream.length,'sha256':stream.digest.hexdigest()}


def same_archive(path,items):
    """Regenerate the trusted byte stream without storing a second archive."""
    ordinary(path)
    size,hash_=measure(path)
    require(zip_stream(items)==dict(size=size,sha256=hash_),'ZIP mismatch: '+path.name)
    # Independently read each stream as an installer would. No extraction to disk.
    with zipfile.ZipFile(path,'r') as z:
        require(z.namelist()==sorted(items),'ZIP members: '+path.name)
        for name,(_,expected) in items.items():
            require(z.getinfo(name).file_size==expected['size'],'ZIP size: '+name)
            with z.open(name) as stream:
                h=hashlib.sha256()
                for b in iter(lambda:stream.read(CHUNK),b''):
                    h.update(b)
                require(h.hexdigest()==expected['sha256'],'ZIP bytes: '+name)
    return {'size':size,'sha256':hash_}


def exact_tree(root,names):
    ordinary(root,True)
    allowed=set(names)
    folders={p.as_posix() for name in allowed for p in Path(name).parents}
    def walk(path):
        for p in path.iterdir():
            key=p.relative_to(root).as_posix()
            if key in folders:
                ordinary(p,True)
                walk(p)
            else:
                require(key in allowed,'Unexpected installed item: '+key)
                ordinary(p)
                allowed.remove(key)
    walk(root)
    require(not allowed,'Missing files in tree')


def checked_items(planned,roots,part):
    return {path:(safe_file(roots[f['root']],f['path']),f)
            for path,f in planned['files'].items() if f['part']==part}


def record(raw):
    return (raw,{'size':len(raw),'sha256':digest(raw)})


def verify_tree(plan,root,with_developer):
    """Only the immutable program directory is in scope. User data is elsewhere."""
    files={p:f for p,f in plan['files'].items() if f['part']=='base' or
           with_developer and f['part']=='developer'}
    exact_tree(root,files)
    for path,expected in files.items():
        p=safe_file(root,path)
        require(measure(p)==(expected['size'],expected['sha256']),'Installed bytes: '+path)
        if plan['target'].startswith('linux') and expected.get('executable'):
            require(p.stat().st_mode&0o111,'Program lacks execute permission: '+path)


def produce(plan,roots,directory,write):
    names={'base.zip','developer.zip','Lite.zip','Full.zip','layout.json'}
    validate_names(plan['files'])
    require(len(plan['files'])<=32769,'Too many files')
    if not write:
        exact_tree(directory,names)
    def archive(name,items):
        path=directory/name
        if write:
            with path.open('xb') as f:
                zip_stream(items,f)
        return same_archive(path,items)

    index={'schema':1,'target':plan['target'],'version':plan['version'],'qt':plan['qt'],
           'parts':{},'files':{}}
    setup=checked_items(plan,roots,'bootstrap')
    require(len(setup)==1,'Single setup binary required')
    setup_name,(_,setup_source)=next(iter(setup.items()))
    index['setup']={'name':setup_name,**{k:setup_source[k] for k in ('size','sha256')}}
    payload={}
    for part in ('base','developer'):
        items=checked_items(plan,roots,part)
        require(items,'Empty payload')
        for path,(_,f) in items.items():
            index['files'][path]={k:f[k] for k in ('part','size','sha256','executable')}
        name=part+'.zip'
        info=archive(name,items)
        require(0<info['size']<=0x7fffffff,'Payload exceeds setup limit')
        index['parts'][part]={'path':'payload/'+name,**info}
        if part=='developer':
            index['parts'][part]['requiresBase']=index['parts']['base']['sha256']
        payload['payload/'+name]=(directory/name,info)
    contents=document(index)
    require(len(contents)<=16*1024**2,'Installation index exceeds setup limit')
    if write:
        write_new(directory/'layout.json',contents)
    require((directory/'layout.json').read_bytes()==contents,'Untrusted install index')
    setup['layout.json']=record(contents)
    lite=archive('Lite.zip',setup)
    full=archive('Full.zip',{**setup,**payload})
    exact_tree(directory,names)
    return {'layoutSha256':digest(contents),'Lite':lite,'Full':full,'parts':index['parts']}


def create(plan,roots,out):
    require(not out.exists() and not out.is_symlink() and out.parent.is_dir(),'Need a new output directory')
    with tempfile.TemporaryDirectory(prefix='.nm-package-',dir=out.parent) as tmp:
        folder=Path(tmp)/'verified'
        folder.mkdir()
        result=produce(plan,roots,folder,True)
        require(not out.exists() and not out.is_symlink(),'Destination already exists')
        folder.rename(out)
    return result
