from pathlib import Path
import subprocess,json,ctypes
b=Path('C:/Projects/TimeLearnerWorker');s=b/'source-frozen-physical-model-evaluation-win-a2'
def git(*args):
 return subprocess.check_output(['git','-C',str(s),*args],creationflags=subprocess.CREATE_NO_WINDOW,stderr=subprocess.PIPE).decode().strip()
r=dict(head=git('rev-parse','HEAD'),common=git('rev-parse','--path-format=absolute','--git-common-dir'),gitdir=git('rev-parse','--absolute-git-dir'),remotes=git('remote','-v'),branch_available=subprocess.run(['git','-C',str(s),'cat-file','-e','ed2cf4da1637f4aa2125411f7209aeedc92e1a47^{commit}'],creationflags=subprocess.CREATE_NO_WINDOW,stdout=subprocess.PIPE,stderr=subprocess.PIPE).returncode==0)
r['script_projection_paths']=[str(x) for x in b.glob('source*') if x.is_dir() and ('python' in x.name or 'metadata' in x.name)]
print(json.dumps(r))
