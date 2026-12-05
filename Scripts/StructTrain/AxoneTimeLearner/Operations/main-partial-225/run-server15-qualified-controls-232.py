"""Execute the published serial/ten-worker qualification for both real runtimes."""
import hashlib,json,os,socket,subprocess,sys,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');EXCHANGE=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');SOURCE=CTL/'qualified-controls229-source-01';out=CTL/'qualified-controls232-server15-sequence-01'
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir();sys.dont_write_bytecode=True;sys.path.insert(0,str(SDK))
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','')
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
BIN='e00166664dc09686c2b2dd8cc730a0d15faed48e'
state=dict(kind='axone_server15_published_qualified_control_sequence',finished=False,complete=False,models_executed=None,
    publication_bin_commit=BIN,phases=[],scientific_matrix_executed=False)
def read(p):return json.loads(Path(p).read_bytes())
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
save()
try:
    pack=CTL/'232-control-bin-01.pack';manifest=read(CTL/'232-control-bin-01.json')
    assert hashlib.sha256(pack.read_bytes()).hexdigest()==manifest['sha256']and manifest['bin_commit']==BIN
    with pack.open('rb')as stream:
        imported=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',r'C:\Projects\nmsdk-axone-timelearner\Bin','index-pack','--stdin'],
            stdin=stream,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
    assert imported.returncode==0,imported.stderr.decode(errors='replace')
    for root in ('b80d969b','63e99adf'):
        bundle=EXCHANGE/'Control/qualified-runtime-controls-v1'/root/'n15'
        for path in sorted(bundle.glob('*.json')):
            relative='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/execution/qualified-runtime-controls-v1/'+root+'/n15/'+path.name
            published=subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',r'C:\Projects\nmsdk-axone-timelearner\Bin','show',BIN+':'+relative],creationflags=0x08000000)
            assert published==path.read_bytes()
        assert len(list(bundle.glob('*.json')))==12
        for phase in ('serial','parallel'):
            row=dict(compiled_root=root,phase=phase);state['phases'].append(row);save()
            name='qualified232-'+root+'-'+phase+'-group-01'
            with OwnedWorker(python=sys.executable,entry=SOURCE/'Run-AxoneQualifiedRuntimeGroup.py',arguments=['--contract-directory',str(bundle),'--phase',phase],
                output=DATA/'Reviews'/name,memory_bytes=16*1024**3,maximum_processes=64,maximum_wall_seconds=7200)as worker:job=worker.wait()
            row['native_group_owned_job']=job;save();assert natural(job),'Physical control failed; preserve, never replay automatically'
            final=CTL/('qualified232-'+root+'-'+phase+'-reading-01')
            with OwnedWorker(python=sys.executable,entry=SOURCE/'Finalize-Server15QualifiedRuntimeControls.py',
                arguments=['--contract-directory',str(bundle),'--phase',phase,'--output',str(final)],output=DATA/'Reviews'/(name+'-finalizer'),
                memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=18000)as worker:job=worker.wait()
            row['finalizer_owned_job']=job;save();assert natural(job),'Reader/metadata failed; scientific controls must not be repeated'
            actual=read(final/'result.json');assert actual['complete'];row['complete']=True;save()
    state['complete']=True
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
