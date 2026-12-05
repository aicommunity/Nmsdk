"""Export the current queue config branch without changing any checkout or ref."""
import hashlib,json,os,socket,subprocess,uuid
from datetime import datetime,timezone
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');assert socket.gethostname().upper()=='AQUA3060'
git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
repo=r'C:\Projects\nmsdk-axone-timelearner\Bin';branch='refs/heads/work/axone_timelearner/236-main-peer-dispatch';base='53577140463fa9ca89d03b2da68772e614bd0672'
command=[git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',repo]
head=subprocess.check_output([*command,'rev-parse','--verify',branch],creationflags=0x08000000).decode().strip()
out=CTL/'peer-main-queue236-exports'/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')+'-'+head[:8]);out.mkdir(parents=True)
with(out/'bin.pack').open('xb')as stream:
    done=subprocess.run([*command,'pack-objects','--stdout','--revs'],input=(head+'\n^'+base+'\n').encode(),stdout=stream,stderr=subprocess.PIPE,creationflags=0x08000000)
assert done.returncode==0,done.stderr.decode(errors='replace')
raw=(out/'bin.pack').read_bytes();value=dict(kind='axone_peer_main_queue_configuration_git_export',complete=True,models_executed=False,
    branch=branch,head=head,base=base,output=str(out),pack=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
(out/'result.json').write_text(json.dumps(value,indent=2)+'\n')
tmp=CTL/('queue236-export-'+uuid.uuid4().hex+'.tmp');tmp.write_text(json.dumps(value,indent=2)+'\n');os.replace(tmp,CTL/'peer-main-queue236-export-latest.json')
