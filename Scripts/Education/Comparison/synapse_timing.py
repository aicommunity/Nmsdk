"""Step changes in the public TC properties on the live CSNMMethods graph."""
from rest_outputs import samples,project,execute,os,Path,sys,sha,sdk,base
from parallel_parents import git,read,write,out,blobs
import re,subprocess

store=Path('.lab/history/Nmsdk-PulseLib.git')
lab=Path('.lab/timing-study')
old='59fff22a97b7717eeb607180739ffb561d7a1944'
path='Core/NPulseSynapse.cpp'
modes=dict(Base=base,Decay='f50c5341b9',Both='6f8342a5d7',Parallel='5adbd00115',Current=old)
def fetch(db,ref):
    return subprocess.check_output(['git','--no-optional-locks','--no-lazy-fetch','-C',str(db),'show',ref+':'+path])
def methods(buf):
    parts=[]
    for name in [b'SetSecretionTC',b'SetDissociationTC',b'AReset']:
        match=re.search(rb'bool NPulseSynapse::'+name+rb'\([^)]*\)\s*\{.*?^\}',buf,re.S|re.M)
        assert match,name
        parts.append(match[0])
    return parts

def prepare():
    src=fetch(sdk,old)
    bodies=methods(src)
    records=[]
    for mode,key in modes.items():
        db=sdk if mode=='Current' else store
        ref=git(db,'rev-parse',key).strip()
        data=src
        blocks=methods(fetch(db,ref))
        for a,b in zip(bodies,blocks):data=data.replace(a,b)
        assert methods(data)==blocks
        p=lab/mode/'NPulseSynapse.cpp'
        p.parent.mkdir(parents=True,exist_ok=True)
        if p.exists():assert data==p.read_bytes()
        else:p.write_bytes(data)
        records.append([mode,ref,sha(data),*map(sha,blocks)])
    final='820a912298d5600aa9cb94b5cdf0c8cfb40129fd'
    data=fetch(sdk,final)
    assert (sdk/path).read_bytes().replace(b'\r\n',b'\n')==data
    records.append(['Final',final,sha(data),*map(sha,methods(data))])
    write('Timing-Sources','mode source file_sha256 secretion_sha256 dissociation_sha256 reset_sha256',records)

def run(version,program,folder):
    for rep in [1,2]:
        for case in ('constant','change','limits'):
            dest=(folder/version/str(rep)/case).resolve()
            project(dest,2000,'original')
            env=dict(os.environ,NMSDK_EDUCATION_PROBE=str(dest/'timing.tsv'),
                     NMSDK_EDUCATION_HZ='2000',NMSDK_EDUCATION_TIMING=case)
            execute(program.resolve(),dest,[],dest/'console.log',env)
            assert not any(line.startswith(b'E') for line in (dest/'console.log').read_bytes().splitlines())
            (dest/'program.sha256').write_text(sha(program.read_bytes()))
            print(version,rep,case,sha((dest/'timing.tsv').read_bytes())[:12],flush=True)

if __name__=='__main__':
    if len(sys.argv)==1:prepare()
    else:run(sys.argv[1],*map(Path,sys.argv[2:]))
