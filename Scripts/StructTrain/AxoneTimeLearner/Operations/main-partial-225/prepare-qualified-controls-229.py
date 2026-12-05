"""Import published source objects, then prepare controls as each real CPP closes."""
import ast,hashlib,json,os,socket,subprocess,sys,time,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SOURCE=CTL/'qualified-controls229-source-01';out=CTL/'qualified-controls229-preparation-03'
ROOT='7fbf822c4578ddfebb80e93a7cd6ed9d378d5785';PACK=CTL/'229-root-01.pack'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir()
sys.dont_write_bytecode=True;sys.path[:0]=[str(SOURCE),str(Path(r'C:\Projects\nmsdk-axone-sdks\63e99adf'))]
os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','')
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
import qualified_runtime_control as c
import qualified_axone_runtime as q
state=dict(kind='axone_qualified_control_contract_preparation_queue',finished=False,complete=False,models_executed=False,prepared=[],failed=[])
def read(p):return json.loads(Path(p).read_bytes())
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def git(repo,*args):
    result=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
    assert result.returncode==0,(args,result.stdout.decode(errors='replace'),result.stderr.decode(errors='replace'))
    assert not result.stderr.strip(),(args,result.stderr.decode(errors='replace'))
    return result.stdout
save()
try:
    qualification=read(CTL/'qualified-controls229-source-qualification-01/result.json')
    assert qualification['finished']and qualification['complete']and qualification['tests_passed']==38 and not qualification['models_executed']
    manifest=read(SOURCE/'source.json');assert manifest['producer_source_commit']==ROOT
    for r in manifest['files']:
        raw=(SOURCE/r['name']).read_bytes();assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256'];ast.parse(raw)
    assert hashlib.sha256(PACK.read_bytes()).hexdigest()=='448e8f1f88de0e8840bfa6821376f5d468de83a06daa629af41bcd5edc4bcd1a'
    # This task owns only the private transport metadata, never a frozen SDK.
    # Preserve the old CRLF record; this Git reads its CR as part of the path.
    alternate=CTL/'arbor-source-refresh-transport-01/root.git/objects/info/alternates'
    old=alternate.read_bytes();assert old==b'C:\\Projects\\nmsdk-axone-timelearner\\.git\\objects\r\n'
    target=Path(r'C:\Projects\nmsdk-axone-timelearner\.git\objects');assert target.is_dir()
    (out/'root-alternates-before.bin').write_bytes(old)
    alternate.write_bytes(b'C:/Projects/nmsdk-axone-timelearner/.git/objects\n')
    for repo in (Path(r'C:\Projects\nmsdk-axone-timelearner'),CTL/'arbor-source-refresh-transport-01/root.git'):
        # A filename argument only writes an index beside the transport pack;
        # --stdin installs the pack in this repository's actual object store.
        with PACK.open('rb')as stream:
            imported=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),'index-pack','--stdin'],
                stdin=stream,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
        assert imported.returncode==0,imported.stderr.decode(errors='replace')
        assert git(repo,'cat-file','-t',ROOT).decode().strip()=='commit'
        git(repo,'update-ref','refs/heads/work/axone_timelearner/229-qualified-numerical-controls',ROOT)
        assert git(repo,'rev-parse',ROOT).decode().strip()==ROOT
    pending=[(profile,node)for profile in q.PROFILES for node in q.PROFILES[profile]['metadata']]
    deadline=time.monotonic()+12*3600
    while pending:
        for profile,node in pending[:]:
            name=q.metadata_label(profile,node);pointer=DATA/'Seals'/name/'pointer.archive.json'
            if not pointer.exists():continue
            terminal=read(pointer)['status']
            if terminal['native_checks_passed']is not True:
                state['failed'].append(dict(profile=profile,node=node,error='Actual CPP rejected; no physical model started'));pending.remove((profile,node));save();continue
            output=CTL/('qualified-control-'+q.PROFILES[profile]['root'][:8]+'-'+c.NODES[node]+'-preparation-01')
            with OwnedWorker(python=sys.executable,entry=SOURCE/'Prepare-Server15QualifiedRuntimeControls.py',
                arguments=['--profile',profile,'--node',node,'--producer-root',ROOT,'--output',str(output)],
                output=DATA/'Reviews'/('qualified229-'+q.PROFILES[profile]['root'][:8]+'-'+c.NODES[node]+'-prepare-job'),
                memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=900)as worker:job=worker.wait()
            pending.remove((profile,node))
            row=dict(profile=profile,node=node,owned_job=job,preparation_result=str(output/'result.json'))
            if job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']:
                prepared=read(output/'result.json');assert prepared['complete']and not prepared['models_executed'];state['prepared'].append(row)
            else:row['error']='Publisher failed, preserve its permanent claims and do not retry automatically';state['failed'].append(row)
            save()
        state['pending']=[dict(profile=p,node=n)for p,n in pending];save()
        assert time.monotonic()<deadline,'CPP observation deadline; no scientific execution was started'
        if pending:time.sleep(10)
    state['complete']=not state['failed']
except Exception as error:
    state['error']=traceback.format_exc()
    if isinstance(error,subprocess.CalledProcessError):state['git_error_output']=error.output.decode(errors='replace')
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
