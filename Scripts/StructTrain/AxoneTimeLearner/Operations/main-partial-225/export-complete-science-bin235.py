"""Wait for the four config publications and export their exact Git history."""
import hashlib,json,socket,subprocess,time
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');out=CTL/'science-bin235-export-02'
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir()
deadline=time.monotonic()+8*3600
while True:
    value=json.loads((CTL/'qualified-science235-publication-01/result.json').read_bytes())
    if value['finished']:
        assert value['complete']and len(value['publications'])==4 and not value['failures'];break
    assert time.monotonic()<deadline,'Publication observation deadline does not authorize any model replay'
    time.sleep(5)
git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
repo=r'C:\Projects\nmsdk-axone-timelearner\Bin';branch='refs/heads/work/axone_timelearner/235-main-peer-dispatch';base='4d2f2e844f1c6132a247d742512bb168e9383b78'
command=[git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',repo]
head=subprocess.check_output([*command,'rev-parse','--verify',branch],creationflags=0x08000000).decode().strip();assert head==value['last_bin_commit']
with(out/'bin.pack').open('xb')as stream:
    done=subprocess.run([*command,'pack-objects','--stdout','--revs'],input=(head+'\n^'+base+'\n').encode(),stdout=stream,stderr=subprocess.PIPE,creationflags=0x08000000)
assert done.returncode==0,done.stderr.decode(errors='replace')
raw=(out/'bin.pack').read_bytes();value=dict(kind='axone_scientific_configuration_git_export',complete=True,models_executed=False,branch=branch,head=head,base=base,publication_count=4,pack=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
(out/'result.json').write_text(json.dumps(value,indent=2)+'\n')
