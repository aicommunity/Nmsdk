"""Bundle the new multistate and historical N05 measurements, preserving prior deliveries."""
from supplement import git,sha,Path,sys,zipfile,csv
import shutil,hashlib
from campaign import root,table

def write_raw(target,items):
    files={}
    for folder,label in items:
        assert (folder/'versions.csv').is_file()
        files[label+'/versions.csv']=folder/'versions.csv'
        for p in folder.glob('[0-9][0-9][0-9]/**/*'):
            if p.suffix in ('.csv','.txt','.mat') and p.is_file():
                files[label+'/'+p.relative_to(folder).as_posix()]=p
    assert len(files)>0
    with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for name,p in sorted(files.items()):z.write(p,name)
    with zipfile.ZipFile(target) as z:
        assert sorted(z.namelist())==sorted(files)
        assert all(z.read(name)==p.read_bytes() for name,p in files.items())
    print(target,len(files),sha(target))

def raw(base,target):
    target.mkdir()
    studies=['ms01MS','ms01MS_grid','ms02MS_orig','ms03reset','ms03loop']
    write_raw(target/'Simulink-Multistate.zip',[(base/k,k) for k in studies])
    hist=sorted((base/'n05history1').glob('v*'))+sorted((base/'n05history2').glob('v*'))
    assert [p.name for p in hist]==['v%02d'%j for j in range(1,34)]
    write_raw(target/'Simulink-Evolution.zip',[(p,p.name) for p in hist])

    index=[]
    for part in ('Multistate','Evolution'):
        source='Results/'+('Multistate' if part=='Multistate' else '2015/Evolution')+'/Signals.csv'
        with (root/source).open(encoding='utf-8-sig') as file:
            ledger=list(csv.DictReader(file))
        path=target/f'Simulink-{part}.zip'
        with zipfile.ZipFile(path) as z:
            seen=set()
            for name in sorted(z.namelist()):
                if not name.endswith('_0_1/run.mat'):continue
                batch,model,trial,_=name.split('/')
                mode=trial[:-4]
                pairs=[r for r in ledger if r['mode']==mode and r.get('pair',batch)==batch]
                assert pairs and (mode,batch) not in seen
                seen.add((mode,batch))
                other=name.replace('_0_1/run.mat','_0_2/run.mat')
                size=0
                for run in (name,other):
                    for row in pairs:
                        data=z.read(run[:-7]+row['file'])
                        assert hashlib.sha256(data).hexdigest()==row['sha256_both']
                        size+=len(data)
                h=lambda n:hashlib.sha256(z.read(n)).hexdigest()
                index.append([f'{model}-{mode}-0',path.name,source,len(pairs),size,name,h(name),other,h(other)])
    assert len(index)==len(set(r[0] for r in index))==73
    table('MATLAB/Direct/Archive-Supplement','series archive ledger pairs csv_bytes_total run1 run1_sha256 run2 run2_sha256',index)
    print('series',len(index),'pairs',sum(r[3] for r in index))

def package(dest,prior,archive):
    assert prior.parent==dest.parent and not dest.exists()
    assert sha(prior/'SHA256SUMS.txt')=='222a2eadd2b9804976eacc1b0f4cb43afa9abca6e32c6a9d7ebd0f72f9315552'
    with (prior/'Versions.csv').open(encoding='utf-8-sig') as f:
        previous={r['repo']:r['current'] for r in csv.DictReader(f)}
    assert previous['.']=='5e2176d1202b991b7bea88a2e5e02dc229082449'
    changes=[];versions=[]
    for repo,parent in previous.items():
        assert git(repo,'branch','--show-current')=='work/nm-education' and not git(repo,'status','--porcelain')
        commit=git(repo,'rev-parse','HEAD')
        git(repo,'merge-base','--is-ancestor',parent,commit)
        if repo!='.':assert git('.','rev-parse','HEAD:'+repo)==commit
        versions.append([repo,parent,commit])
        for name in git(repo,'diff','--name-only','-z',parent,commit).split(chr(0)):
            if not name or (repo=='.' and name in previous):continue
            p=Path(repo)/name
            assert p.is_file()
            changes.append(p)
    for name in ['Multistate','2015/Evolution']:
        assert root/'Results'/name/'README-RU.md' in changes
    dest.mkdir()
    with (dest/'Versions.csv').open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['repo','parent','current']);w.writerows(versions)
    with zipfile.ZipFile(dest/'Source-delta.zip','x',zipfile.ZIP_DEFLATED) as z:
        for p in changes:z.write(p,p.as_posix())
    with zipfile.ZipFile(dest/'Source-delta.zip') as z:
        assert all(z.read(p.as_posix())==p.read_bytes() for p in changes)
    for name in ('Simulink-Multistate.zip','Simulink-Evolution.zip'):
        data=archive/name
        shutil.copyfile(data,dest/name)
        assert sha(data)==sha(dest/name)
        with zipfile.ZipFile(dest/name) as z:assert z.testzip() is None
    for name in ['Results/Multistate','Results/2015/Evolution']:
        shutil.copytree(root/name,dest/name)
    for f in ['Parameters/Coupling-Links.csv','Parameters/Coupling-Masks.csv','Experiments/Multistate.json',
              'Results/2015/Cycle-Raster.csv','MATLAB/Direct/Archive-Supplement.csv','Compatibility.csv','Results/N03-Source/Events.csv']:
        (dest/f).parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(root/f,dest/f)
    for path in [dest/'Results/Multistate/README-RU.md',dest/'Results/2015/Evolution/README-RU.md']:
        import re
        report=path.read_text(encoding='utf-8')
        def check(m):
            key,link=m.groups()
            return m[0] if (path.parent/link).exists() or link.startswith('https://') else key
        path.write_text(re.sub(r'\[([^\]]+)\]\(([^)]+)\)',check,report),encoding='utf-8')
    (dest/'README-RU.md').write_text("""# Состояния мембраны и исторические схемы N05

[Удержание возбуждения и торможение](Results/Multistate/README-RU.md) · [Схемы N05](Results/2015/Evolution/README-RU.md)

Архивы Simulink содержат временные ряды CSV обоих повторов, настройки решателя, маски и таблицы портов. В Results/Multistate сохранены массивы C++ в формате NPZ. Оба повтора C++ проверены по контрольным суммам. Source-delta.zip содержит изменения относительно предыдущего комплекта N05-Cycles. Для восстановления всей программной среды используйте ревизии из Versions.csv. Единица времени в рядах — секунда. Потенциал безразмерен.
""",encoding='utf-8')
    files=sorted(p for p in dest.rglob('*') if p.is_file())
    entries=[(sha(p),p.relative_to(dest).as_posix()) for p in files]
    (dest/'SHA256SUMS.txt').write_bytes(''.join(f'{h}  {n}\n' for h,n in entries).encode())
    assert all(sha(dest/n)==h for h,n in entries)
    print(len(files),sha(dest/'SHA256SUMS.txt'))

if __name__=='__main__':
    args=list(map(Path,sys.argv[2:]))
    {'raw':raw,'package':package}[sys.argv[1]](*args)
