"""Admit the Git-published read-only case062 configuration, then run its reader."""
import hashlib,json,os,runpy,socket,subprocess,sys
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');OUT=C/'noncontiguous273-source-qualification-02';SOURCE=OUT/'source'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','')

def read(path):
    path=Path(path);assert path.stat().st_size<=1024**2
    return json.loads(path.read_bytes())
def record(path):
    path=Path(path)
    with path.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=path.stat().st_size,sha256=digest)

assert record(Path(__file__))==record(SOURCE/'run-noncontiguous273.py')
owner=read(C/'noncontiguous273-source-owner-02/result.json')
assert owner['finished']and owner['complete']and owner['owned_job']['all_processes_closed']and owner['owned_job']['returncode']==0
qualified=read(OUT/'result.json');assert owner['qualification']==qualified and qualified['complete']and qualified['tests_passed']==30
config_path=OUT/'execution-config.json';assert record(config_path)=={k:qualified['execution_config'][k]for k in('bytes','sha256')}
publication=read(C/'noncontiguous273-launch-source-02/publication.json');package=publication['bin_pack'];pack=C/package['name']
assert record(pack)=={k:package[k]for k in('bytes','sha256')}
with pack.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',r'C:\Projects\nmsdk-axone-timelearner\Bin','index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
assert done.returncode==0
expected='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/execution/noncontiguous273/case062-analysis-v2.json'
assert publication['workspace_path']==expected
raw=subprocess.check_output([str(GIT),'-C',r'C:\Projects\nmsdk-axone-timelearner\Bin','show',publication['bin_commit']+':'+expected],creationflags=0x08000000)
assert raw==config_path.read_bytes().replace(b'\r\n',b'\n')
driver=SOURCE/'audit-g06-noncontiguous273.py';sys.argv=[str(driver),'--config',str(config_path)]
runpy.run_path(str(driver),run_name='__main__')
