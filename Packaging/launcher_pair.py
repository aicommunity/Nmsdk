"""Bind a standalone launcher to an independently pinned setup index, outside the medium."""
import argparse
from pathlib import Path
import tempfile
from layout import (checked_chunks, digest, document, exact_tree, load, measure, ordinary, require,
                    safe_file, sha, write_new)
from native import TARGETS
from packages import native_format
from release import version_ok


def checked_setup(target,layout,layout_pin,setup):
    for path in (layout,setup):
        ordinary(path)
    require(layout.name=='layout.json' and sha(layout_pin) and measure(layout)[1]==layout_pin,'Index mismatch')
    index=load(layout)
    require(set(index)=={'schema','target','qt','version','files','setup','parts'} and index['schema']==1
            and index['target']==target and index['qt']==TARGETS[target][1] and version_ok(index['version'])
            and document(index)==layout.read_bytes(),'Unexpected installation index')
    ext='.exe' if target.startswith('win') else ''
    install_name='NeuroModelerSetup'+ext
    require('NeuroModelerLauncher'+ext not in index['files'],'Use a separate launcher')
    native_format(setup,'setup',target)
    size,stamp=measure(setup)
    require(setup.name==install_name and index['setup']==dict(name=install_name,sha256=stamp,size=size),
            'Installer mismatch')
    version=index['version']
    return dict(schema=1,target=target,version=version,layoutSha256=layout_pin,setupSha256=stamp,
                scope='local-test' if version.startswith('0.0.0.') else 'review-required')


def pair(target,layout,layout_pin,launcher,launcher_pin,setup):
    record=checked_setup(target,layout,layout_pin,setup)
    ordinary(launcher)
    launch_name='NeuroModelerLauncher'+('.exe' if target.startswith('win') else '')
    require(launcher.name==launch_name,'Use a separate launcher')
    n,h=measure(launcher)
    require(sha(launcher_pin) and h==launcher_pin and n>0,'Launcher pin mismatch')
    native_format(launcher,'program',target)
    return dict(record,launcher=dict(name=launch_name,sha256=h,size=n))


def output(record,launcher,out,create):
    blob=document(record)
    item=record['launcher']
    if create:
        require(out.parent.is_dir() and not out.exists() and not out.is_symlink(),'Choose a new folder')
        with tempfile.TemporaryDirectory(dir=out.parent,prefix='.nm-launch-') as tmp:
            stage=Path(tmp)/'Launcher'
            stage.mkdir()
            path=stage/item['name']
            with path.open('xb') as f:
                for part in checked_chunks(launcher,item):
                    require(f.write(part)==len(part),'Short copy')
            if record['target'].startswith('linux'):
                path.chmod(0o755)
            write_new(stage/'launcher.json',blob)
            require(not out.exists() and not out.is_symlink(),'Destination occupied')
            stage.rename(out)
    exact_tree(out,['launcher.json',item['name']])
    require(safe_file(out,'launcher.json').read_bytes()==blob and
            measure(safe_file(out,item['name']))==(item['size'],item['sha256']),'Changed launcher set')
    if record['target'].startswith('linux'):
        require(safe_file(out,item['name']).stat().st_mode & 0o111,'Launcher is not executable')
    return digest(blob)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['prepare','verify'])
    parser.add_argument('--target',choices=TARGETS,required=True)
    for name in ('layout','launcher','setup','out'):
        parser.add_argument('--'+name,required=True,type=Path)
    for name in ('launcher','layout'):
        parser.add_argument('--'+name+'-sha256',required=True)
    a=parser.parse_args()
    record=pair(a.target,a.layout,a.layout_sha256,a.launcher,a.launcher_sha256,a.setup)
    print(record['scope'],output(record,a.launcher,a.out,a.action=='prepare'))


if __name__=='__main__':
    main()
