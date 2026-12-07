from pathlib import Path
import hashlib,json
original=Path(__file__).with_name('timelearner-windows-terminal-data8-sdk-git-prepare-20261119-a1.py')
resumer=Path(__file__).with_name('timelearner-windows-terminal-data8-sdk-git-resume-20261119-a1.py')
data=original.read_bytes();assert hashlib.sha256(data).hexdigest()=='82291bb331086be1fe72ca2f0d9d76ce76e7b949cee971e9560b0e6420dc1e26'
# Reuse the exact checked resume transformation, but add the ordinary Git
# policy objects needed by a partial clone before its strict clean-status check.
script=resumer.read_text(encoding='utf-8')
start=script.index('text=data.decode');stop=script.index('exec(compile(text')
exec(script[start:stop],globals())
marker="transfer.mkdir(parents=True)"
# The first resume transformation already changes that marker to an assertion.
marker='assert transfer.is_dir()'
assert text.count(marker)==1
hydrate="""
policy_checks=[]
def hydrate_policies(repo,role):
    mapping={'root':'Nmsdk','Rdk':'Rdk','Bin':'Nmsdk-Bin','Libraries/Nmsdk-PulseLib':'Nmsdk-PulseLib'}
    url='https://github.com/aicommunity/'+mapping.get(role,role.split('/')[-1])+'.git'
    git(repo,'config','remote.origin.url',url)
    policies=[]
    for item in git(repo,'ls-tree','-r','-z','HEAD').split(b'\\0'):
        if not item:continue
        header,name=item.split(b'\\t',1);mode,kind,oid=header.decode().split();name=name.decode()
        if kind=='blob' and PurePosixPath(name).name in ('.gitignore','.gitattributes','.gitmodules'):
            policies.append((name,oid))
    prior_env=dict(env,GIT_NO_LAZY_FETCH='1')
    before=subprocess.run(['git','-C',str(repo),'status','--porcelain','--untracked-files=all','--ignore-submodules=all'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,timeout=30,creationflags=subprocess.CREATE_NO_WINDOW)
    for name,oid in policies:
        raw_policy=subprocess.check_output(['git','-C',str(repo),'cat-file','blob',oid],env=dict(env,GIT_NO_LAZY_FETCH='0'),stderr=subprocess.PIPE,timeout=90,creationflags=subprocess.CREATE_NO_WINDOW)
        assert len(raw_policy)<=1024**2
    after=git(repo,'status','--porcelain','--untracked-files=all','--ignore-submodules=all')
    assert not after.strip()
    policy_checks.append(dict(role=role,policy_objects=len(policies),before_returncode=before.returncode,before_stderr=before.stderr.decode('utf-8',errors='replace')[-1500:],after_clean=True))
"""
text=text.replace(marker,marker+hydrate)
needle="        assert not git(repo,'status','--porcelain','--untracked-files=all','--ignore-submodules=all').strip()"
assert text.count(needle)==1
text=text.replace(needle,"        hydrate_policies(repo,role)\n"+needle)
needle="    assert not git(repo,'status','--porcelain','--untracked-files=all','--ignore-submodules=all').strip()\n    records.append(record)"
assert text.count(needle)==1
text=text.replace(needle,"    hydrate_policies(repo,role)\n"+needle)
needle="(controls/'prepare.py').write_bytes(Path(__file__).read_bytes())"
assert text.count(needle)==1
text=text.replace(needle,needle+"\n(controls/'git-policy-hydration.json').write_bytes(raw(policy_checks))\n(controls/'prepare-first-resume.py').write_bytes(resumer.read_bytes())")
exec(compile(text,str(original),'exec'),globals())
