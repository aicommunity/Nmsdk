"""Read the November 2015 tree from the same full NeuroMatlab clone without checking it out."""
import hashlib,io,zipfile,subprocess,csv,sys
from pathlib import Path
from campaign import root

revision='857280b819dad25cea10af94accf8a49fbe2fa2c'
src=Path('.lab/NeuroMatlab')
def git(*args):
    return subprocess.check_output(['git','-C',str(src),'--no-lazy-fetch',*args])

def create(folder):
    assert git('rev-parse','--is-shallow-repository').strip()==b'false'
    assert git('rev-parse',revision).strip().decode()==revision
    assert not git('status','--porcelain')
    with (root/'MATLAB/Sources.csv').open(encoding='utf-8-sig') as f:models=list(csv.DictReader(f))
    ids={models[i-1]['model']:i+200 for i in [11,16]}
    output=[]
    with zipfile.ZipFile(io.BytesIO(git('archive','--format=zip',revision))) as arc:
        for name in sorted(arc.namelist()):
            if name.endswith('/'):continue
            dest=(folder/name).resolve()
            assert dest.is_relative_to(folder)
            data=arc.read(name)
            sha=hashlib.sha256(data).hexdigest()
            if dest.exists():assert dest.read_bytes()==data
            else:
                dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_bytes(data)
            output.append([ids.get(name,0),name,sha,revision])
    assert {q[0] for q in output}=={0,211,216}
    assert (folder/'NeuroModelerLibrary.mdl').is_file()
    assert {p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()}=={q[1] for q in output}
    with (root/'MATLAB/Sources2015.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['series_id','model','sha256','revision'])
        writer.writerows(output)
    print(revision,len(output),'files')

if __name__=='__main__':create(Path(sys.argv[1]).resolve())
