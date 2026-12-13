"""Trace selected MATLAB outputs to an earlier library load in the same research copy."""
from snapshot2015 import git,revision,src
from campaign import root,Path,sys,table,csv,hashlib
import re,zipfile,io

current='38938b6858dd26b4492f1f8e1c2b08bcbcd611a0'
batches='baseline1 legacy1 primary1 fixed1 paper2 n02tol n03tol n05tol n05fine ceur2015 oldlong newlong n02special n01tol'.split()

def digest(raw):return hashlib.sha256(raw).hexdigest()

def audit(folder):
    assert git('rev-parse','--is-shallow-repository').strip()==b'false'
    assert git('rev-parse','HEAD').strip().decode()==current and not git('status','--porcelain')
    files={p:digest((src/p).read_bytes()) for p in git('ls-files','-z').decode().split('\0') if p}
    with zipfile.ZipFile(io.BytesIO(git('archive','--format=zip',revision))) as arc:
        archived={p:digest(arc.read(p)) for p in arc.namelist() if not p.endswith('/')}
    rows=[];verified=set()
    extra=['oldhalf','newhalf'] if (folder/'oldhalf').exists() else []
    if (folder/'n03ratio').exists():extra.append('n03ratio')
    groups=batches+extra
    # The two long calculations were logged by one MATLAB batch.
    for title in groups:
        log=folder/(title+'.log')
        if title in ('newlong','newhalf') and not log.is_file():continue
        actual=None
        for line,record in enumerate(log.read_text(encoding='utf-8',errors='replace').splitlines(),1):
            if record.startswith('LIBRARY '):
                lib=Path(record[8:]).resolve()
                actual=lib.parents[1].name
                assert actual==title or (title,actual) in [('oldlong','newlong'),('oldhalf','newhalf')]
                clone=folder/actual/'NeuroMatlab'
                assert lib==clone/'NeuroModelerLibrary.mdl'
                hist=actual in ('ceur2015','oldlong','oldhalf')
                originals=archived if hist else files
                for path,sha in originals.items():
                    assert digest((clone/path).read_bytes())==sha,(actual,path)
                loaded=line;model=None
            elif record.startswith('MODEL '):
                assert actual and line>loaded
                _,number,model=record.split(' ',2)
                opened=line
                mid=int(number)
                if actual=='paper2' and mid==1:mid=101
                project=folder/actual/f'{mid:03d}'
                source=(project/'source.txt').read_text(encoding='utf-8-sig').splitlines()
                assert source==[model,originals[model]],(actual,source,model)
            elif record.startswith('SIM '):
                assert model and line>opened
                entry=re.fullmatch(r'SIM (.+) (\S+) (\d+) #(\d+)',record)
                assert entry,record
                calculated,mode,hz,rep=entry.groups()
                assert calculated==('Paper2022' if actual=='paper2' else Path(model).stem)
                if actual=='primary1' and mid==16:continue
                data=project/f'{mode}_{hz}_{rep}'/'run.mat'
                assert data.is_file() and data not in verified
                verified.add(data)
                rows.append([actual,log.name,loaded,opened,line,revision if hist else current,len(originals),
                             originals[lib.name],model,originals[model],calculated,mid,mode,hz,rep,digest(data.read_bytes())])
    selected={p for n in groups for p in (folder/n).glob('*/*/run.mat') if not(n=='primary1' and p.parents[1].name=='016')}
    assert selected==verified and len(verified)==168+6*len(extra)+6*int('n03ratio' in extra),(len(verified),selected^verified)
    table('MATLAB/Direct/Library-First','batch log library_line model_line sim_line revision checked_files library_sha256 source model_sha256 simulated id mode Hz repeat mat_sha256',rows)
    print(len(verified),'runs in',len(set(r[0] for r in rows)),'snapshots, checked',len(files),len(archived),'sources')

def separate(folder,log):
    # The default MATLAB entry point runs all groups in one batch. Retain
    # the complete original transcript and make per-group copies for the zip.
    groups=batches+['oldhalf','newhalf','n03ratio']
    sections={}
    active=None
    for line in log.read_bytes().splitlines(keepends=True):
        if line.startswith(b'LIBRARY '):
            lib=Path(line[8:].decode('utf-8').strip()).resolve()
            active=lib.parents[1].name
            assert active in groups and lib.parents[2]==folder and active not in sections
            sections[active]=bytearray()
        if active:sections[active].extend(line)
    assert set(sections)==set(groups)
    for title,raw in sections.items():
        dest=folder/(title+'.log')
        if dest.exists():assert dest.read_bytes()==raw
        else:
            with dest.open('xb') as file:file.write(raw)

if __name__=='__main__':
    folder=Path(sys.argv[1]).resolve()
    if len(sys.argv)>2:separate(folder,Path(sys.argv[2]))
    audit(folder)
