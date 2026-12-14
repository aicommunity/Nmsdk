"""Assemble a verified research snapshot, keeping report-relative links intact."""
import csv
import hashlib
import io
import posixpath
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from urllib.parse import unquote

audit='Docs/Audit/'
comparison=audit+'Neuron-Models-Comparison/'
history=audit+'Branch-History/'
samples='Bin/Configs/SpikeSamples/NM-Neurons/'
repos={'.':'939a35b4ad','Rdk':'f0d6078d0a','Bin':'b2b398787',
       'Libraries/Nmsdk-PulseLib':'0d5f11094','.lab/NeuroMatlab':None}


def git(repo,*args):
    return subprocess.check_output(['git','-C',repo,'--no-lazy-fetch',*args]).decode().strip()


def require(condition,detail):
    if not condition:raise ValueError(detail)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def links(name,data):
    if name.endswith('.md') and name.startswith(audit):
        for link in re.findall(r'\]\(([^)\n]+)\)',data.decode('utf-8-sig')):
            if link.startswith(('https:','http:','#','mailto:')):continue
            local=unquote(link.split('#')[0])
            yield posixpath.normpath(posixpath.join(posixpath.dirname(name),local))


def payload():
    require(Path.cwd()==Path(__file__).resolve().parents[3],'start at Nmsdk root')
    chosen=set()
    versions=[]
    for repo,start in repos.items():
        head=git(repo,'rev-parse','HEAD')
        require(not git(repo,'status','--porcelain'),repo)
        tracked=git(repo,'ls-files','-z').split('\0')[:-1]
        if start:
            require(git(repo,'branch','--show-current')=='work/nm-education',repo)
            start=git(repo,'rev-parse',start)
            if repo!='.':require(git('.','rev-parse','HEAD:'+repo)==head,repo)
            names=set(git(repo,'diff','--name-only','-z',start,head).split('\0')[:-1])
            if repo=='.':
                names.update(n for n in tracked if n.startswith((comparison,history,audit+'CSNM-2022/',audit+'Numeric-Parameters-Integrity','Scripts/Education/')))
                names.difference_update(repos)
            elif repo=='Bin':
                names.update(n for n in tracked if ('Bin/'+n).startswith((samples+'ModelComparison/',samples+'Article2022/')))
                names.update(n for n in tracked if ('Bin/'+n).startswith(samples+'CableModel/')
                             and Path(n).suffix.lower() in ('.xml','.ini'))
        else:
            require(head=='38938b6858dd26b4492f1f8e1c2b08bcbcd611a0',head)
            names=set(tracked)
        versions.append((repo,start or '',head))
        for n in names:
            f=Path(repo)/n
            require(f.is_file() and not f.is_symlink(),f)
            chosen.add(f.as_posix())
    for name in sorted(chosen):
        if not name.startswith(audit) or not name.endswith('.md'):continue
        for item in links(name,Path(name).read_bytes()):
            require(not item.startswith(('../','/')),item)
            if Path(item).is_file() and item not in chosen:
                repo=next((k for k in repos if item.startswith(k+'/')),'.')
                git(repo,'ls-files','--error-unmatch','--',Path(item).relative_to(repo).as_posix())
                chosen.add(item)
    return chosen,versions


def verify(file):
    with zipfile.ZipFile(file) as z:
        names=set(z.namelist())
        require(len(names)==len(z.namelist())==len({n.casefold() for n in names}),'name collision')
        folders={p.as_posix() for n in names for p in Path(n).parents}
        lines=z.read('SHA256SUMS.txt').decode().splitlines()
        checked=set()
        count=0
        for line in lines:
            sha,name=line.split('  ',1)
            data=z.read(name)
            require(name not in checked and digest(data)==sha,name)
            checked.add(name)
            for target in links(name,data):
                require(target in names or target in folders,(name,target))
                count+=1
        require(checked==names-{'SHA256SUMS.txt'},'manifest mismatch')
        for field in ('README-RU.md','Repository-Coverage.csv','File-History.csv',
                      'Alternative-Fixes.csv','Configuration-Decisions.csv','Regression-Results.csv','Journal-RU.md'):
            require(history+field in checked,field)
        for field in ('Publications/Publications','Native-PulseLib/Model-Variants','Equations/Equation-Mapping',
                      'Parameters/Parameter-Mapping','Parameters/Parameter-Lifecycle','Experiments/Experiment-Matrix',
                      'Results/Measurements','Results/Comparison','Convergence/Convergence',
                      'Results/Discrepancy-Causes','Compatibility','Verified-Map'):
            data=z.read(comparison+field+'.csv').decode('utf-8-sig')
            require(len(list(csv.DictReader(io.StringIO(data))))>0,field)
        projects={r['project'] for r in csv.DictReader(io.StringIO(z.read(comparison+'Verified-Map.csv').decode('utf-8-sig')))}
        require(len(projects)==29,'project count')
        for p in projects:
            for field in ('Model_00.xml','Parameters_00.xml','Interface.xml','project.ini','README.md'):
                require(samples+p+'/'+field in checked,(p,field))
        cable_history=comparison+'Results/Cable/Historical.csv'
        if cable_history in checked:
            cases={row['project'] for row in csv.DictReader(io.StringIO(z.read(cable_history).decode('utf-8-sig')))}
            require(len(cases)==22,'cable control count')
            insensitive={n.casefold() for n in checked}
            for p in cases:
                for field in ('Model_00.xml','Parameters_00.xml','Interface.xml','project.ini'):
                    require((samples+'CableModel/'+p+'/'+field).casefold() in insensitive,(p,field))
        print(len(checked),'files,',count,'links,',len(projects),'projects')


def build(file):
    chosen,versions=payload()
    metadata=io.StringIO()
    csv.writer(metadata,lineterminator='\n').writerows([('repository','baseline','revision'),*versions])
    sums=[]
    with zipfile.ZipFile(file,'x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for name in sorted(chosen|{'Versions.csv'}):
            raw=metadata.getvalue().encode() if name=='Versions.csv' else Path(name).read_bytes()
            z.writestr(name,raw)
            sums.append(f'{digest(raw)}  {name}\n')
        z.writestr('SHA256SUMS.txt',''.join(sums).encode())
    verify(file)


if __name__=='__main__':
    {'build':build,'verify':verify}[sys.argv[1]](Path(sys.argv[2]))
