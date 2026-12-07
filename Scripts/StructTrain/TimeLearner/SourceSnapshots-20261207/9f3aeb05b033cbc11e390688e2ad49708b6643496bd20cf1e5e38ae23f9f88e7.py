from pathlib import Path
import subprocess,json,os
b=Path('C:/Projects/TimeLearnerWorker');env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never');out={}
try:
 r=subprocess.run(['git','-c','maintenance.auto=false','-c','gc.auto=0','ls-remote','https://github.com/aicommunity/Nmsdk.git','refs/heads/codex/timelearner-diagnostic-source-memory'],cwd=b,env=env,capture_output=True,timeout=35,creationflags=subprocess.CREATE_NO_WINDOW);out=dict(returncode=r.returncode,head=r.stdout.decode().split()[0] if r.returncode==0 and r.stdout else None,read_only=True)
except subprocess.TimeoutExpired:out=dict(reason='git_remote_read_timeout',read_only=True)
print(json.dumps(out))
