from pathlib import Path
import hashlib,json
original=Path(__file__).with_name('timelearner-windows-terminal-data8-sdk-git-prepare-20261119-a1.py')
data=original.read_bytes();assert hashlib.sha256(data).hexdigest()=='82291bb331086be1fe72ca2f0d9d76ce76e7b949cee971e9560b0e6420dc1e26'
text=data.decode('utf-8')
text=text.replace('assert all(not p.exists() for p in (source,controls,transfer))',
                  'assert source.is_dir() and transfer.is_dir() and not controls.exists()')
text=text.replace('transfer.mkdir(parents=True)','assert transfer.is_dir()')
needle="    changed=role in ('root','Libraries/Nmsdk-PulseLib')"
assert text.count(needle)==1
resume="""    if (repo/'.git').is_dir():
        sha=rootsha if role=='root' else pulsesha if role=='Libraries/Nmsdk-PulseLib' else old['commit']
        assert git(repo,'rev-parse','HEAD').decode().strip()==sha
        assert not git(repo,'status','--porcelain','--untracked-files=all','--ignore-submodules=all').strip()
        names=[]
        if role in ('root','Libraries/Nmsdk-PulseLib'):
            for entry in git(repo,'ls-tree','-r','-z',sha).split(b'\\0'):
                if not entry:continue
                header,name=entry.split(b'\\t',1);mode,kind,oid=header.decode().split();name=name.decode()
                if kind!='blob':continue
                if role!='root' or name.split('/')[0] not in ('Docs','Reports') or PurePosixPath(name).name in ('.gitattributes','.gitignore','.gitmodules'):
                    assert mode in ('100644','100755');names.append(name)
        else:names=[name[len(role)+1:] for name in prior['namespace'] if name.startswith(role+'/')]
        records.append(dict(role=role,commit=sha,file_count=len(names),transport='already materialized exact Git source, independently revalidated after preparation failure'))
        continue
"""
text=text.replace(needle,resume+needle)
needle="(controls/'prepare.py').write_bytes(Path(__file__).read_bytes())"
assert text.count(needle)==1
text=text.replace(needle,needle+"\n(controls/'prepare-original.py').write_bytes(original.read_bytes())\n(controls/'preparation-failure.json').write_bytes(raw(dict(original_preparation_returncode=1,phase='Bin git status',cause_unproven=True,subsequent_independent_head_and_clean_status_verified=True,original_outcome_unchanged=True,build_started=False)))")
exec(compile(text,str(original),'exec'),globals())
