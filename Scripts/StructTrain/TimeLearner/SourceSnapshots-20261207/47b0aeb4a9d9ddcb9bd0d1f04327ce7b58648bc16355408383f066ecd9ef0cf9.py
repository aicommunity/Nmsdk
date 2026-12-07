from pathlib import Path
import subprocess,json,os,concurrent.futures
base=Path('C:/Projects/TimeLearnerWorker')
env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never',GIT_OPTIONAL_LOCKS='0')
def check(repo):
    try:
        p=subprocess.run(['git','ls-remote','--refs','https://github.com/aicommunity/'+repo+'.git','refs/heads/codex/timelearner-physical-model-data'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=20,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
        rows=p.stdout.decode('ascii',errors='replace').splitlines()
        return dict(repository=repo,returncode=p.returncode,heads=[x.split()[0] for x in rows if len(x.split())==2],error_present=bool(p.stderr))
    except subprocess.TimeoutExpired:return dict(repository=repo,observation_timeout=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:values=list(pool.map(check,('Nmsdk','Nmsdk-PulseLib')))
print(json.dumps(dict(network=values,new_source_exists=(base/'source-terminal-physical-data8-win-a1').exists(),new_transfer_exists=(base/'git-transfers/terminal-physical-data8-win-a1').exists(),new_large_operator_uploaded=(base/'git-transfers/timing-neighbourhood-win-a1/timelearner-windows-terminal-data8-sdk-prepare-20261119-a1.py').exists())))
