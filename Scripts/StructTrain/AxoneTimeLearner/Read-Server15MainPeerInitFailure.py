"""Read exact status of the refused SDK preparation; perform no cleanup or build."""
import json,socket,subprocess
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060'
ctl=Path(r'C:\Projects\nmsdk-axone-control');sdk=Path(r'C:\Projects\nmsdk-axone-sdks\c25e2ed1')
out=ctl/'main-peer-host-init-readback-223-01';assert not out.exists();out.mkdir()
git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
def command(path,args):
    p=subprocess.run([git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(path),*args],capture_output=True,creationflags=0x08000000)
    return dict(arguments=args,returncode=p.returncode,stdout=p.stdout.decode(errors='replace'),stderr=p.stderr.decode(errors='replace'))
owner=json.loads((ctl/'main-peer-host-build-223-owner-01/result.json').read_bytes())
assert owner['finished']and not owner['complete']and owner['prepare_owned_job']['all_processes_closed']
result=dict(kind='axone_refused_main_peer_sdk_status_readback',complete=True,
    models_executed=False,sdk_modified=False,original_failure_preserved=True,
    source_root=str(sdk),root=command(sdk,['status','--porcelain','--untracked-files=all']),
    root_ignoring_modules=command(sdk,['status','--porcelain','--untracked-files=all','--ignore-submodules=all']),
    modules={name:command(sdk/name,['status','--porcelain','--untracked-files=all'])
        for name in('Bin','Libraries/Nmsdk-PulseLib','Rdk')},
    recursive_gitlinks=command(sdk,['submodule','status','--recursive']))
(out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:result[k]for k in('root','root_ignoring_modules','modules')}))
