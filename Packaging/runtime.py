"""Collect an explicit runtime proposal. Never download, install, launch or follow links."""
import argparse
from pathlib import Path
import tempfile

from layout import (checked_chunks,document,exact_tree,measure,ordinary,require,safe_file,
                    validate_names,write_new)
from native import TARGETS,locations,native_files
from packages import native_format


def slots(target):
    return {path:kind for path,(_,kind) in native_files(target).items() if kind!='program'}


def candidates(target,base,developer):
    gui,portal,devgui,course=locations(target)
    return {gui:base/'runtime/Release',portal:base/'portal/Release',
            devgui:developer/'runtime/Release',course:developer/'portal/Release'}


def mappings(target,base,developer,provided):
    """Select either explicit paths from a reviewed input tree or exact Release copies."""
    expected=slots(target)
    validate_names(expected)
    ordinary(provided,True)
    result={}
    supplied=[]
    for path,kind in expected.items():
        if (provided/path).exists():
            src=safe_file(provided,path)
            label='provided'
            supplied.append(path)
        else:
            require(kind not in ('setup','notices'),'Supply the installer and legal notices: '+path)
            prefix,folder=next((k,p) for k,p in candidates(target,base,developer).items() if path.startswith(k))
            src=safe_file(folder,path[len(prefix):])
            label='release'
        native_format(src,kind,target)
        size,stamp=measure(src)
        result[path]=(src,dict(origin=label,kind=kind,size=size,sha256=stamp))
    exact_tree(provided,supplied)
    return result


def stage(sources,out):
    require(out.parent.is_dir() and not out.exists() and not out.is_symlink(),'Choose a new runtime directory')
    with tempfile.TemporaryDirectory(prefix='.nm-runtime-',dir=out.parent) as tmp:
        folder=Path(tmp)/'runtime'
        folder.mkdir()
        for name,(src,record) in sources.items():
            dest=folder/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open('xb') as f:
                for block in checked_chunks(src,record):
                    require(f.write(block)==len(block),'Short runtime write')
            require(measure(dest)==(record['size'],record['sha256']),'Runtime intake changed: '+name)
        exact_tree(folder,sources)
        require(not out.exists() and not out.is_symlink(),'Concurrent runtime creation')
        folder.rename(out)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target',choices=TARGETS,required=True)
    parser.add_argument('--list',action='store_true',help='only list required relative paths')
    for key in ('provided','base-build','developer-build','out'):
        parser.add_argument('--'+key,type=Path)
    args=parser.parse_args()
    if args.list:
        print(document(slots(args.target)).decode(),end='')
        return
    require(all((args.base_build,args.developer_build,args.provided,args.out)),'Missing runtime input')
    sources=mappings(args.target,args.base_build,args.developer_build,args.provided)
    stage(sources,args.out)
    print(document({k:v[1] for k,v in sources.items()}).decode(),end='')


if __name__=='__main__':
    main()
