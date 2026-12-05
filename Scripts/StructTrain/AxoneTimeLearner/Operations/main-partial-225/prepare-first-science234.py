"""Import published source objects, qualify readers, publish four first groups."""
import ast,hashlib,json,os,re,socket,subprocess,sys,time,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
SOURCE=CTL/'qualified-science234-source-01';out=CTL/'qualified-science234-first-preparation-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir();sys.dont_write_bytecode=True;sys.path[:0]=[str(SOURCE),str(SDK)];os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','')
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
state=dict(kind='axone_first_qualified_scientific_group_preparation',finished=False,complete=False,models_executed=False,tests=[],publications=[],failures=[])
def read(p):return json.loads(Path(p).read_bytes())
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
save()
try:
    before=source_closure(SDK);manifest=read(SOURCE/'source.json');producer=manifest['producer_source_commit']
    for r in manifest['packs']:
        path=CTL/r['name'];assert path.stat().st_size==r['bytes']and hashlib.sha256(path.read_bytes()).hexdigest()==r['sha256']
        repo=Path(r'C:\Projects\nmsdk-axone-timelearner')/('Bin'if'bin'in r['name']else'')
        with path.open('rb')as f:
            imported=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),'index-pack','--stdin'],stdin=f,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
        assert imported.returncode==0,imported.stderr.decode(errors='replace')
    for r in manifest['files']:
        raw=(SOURCE/r['name']).read_bytes();assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256']
        if r['name'].endswith('.py'):ast.parse(raw,filename=r['name'])
        published=subprocess.check_output([str(GIT),'-c','gc.auto=0','-C',r'C:\Projects\nmsdk-axone-timelearner','show',producer+':Scripts/StructTrain/AxoneTimeLearner/'+r['name']],creationflags=0x08000000)
        assert published==raw.replace(b'\r\n',b'\n')
    for name in ('test_retained_main_runtime_contract.py','test_retained_main_group_admission.py','test_retained_main_seal.py','test_retained_main_window_audit.py'):
        folder=DATA/'Reviews'/('science234-'+Path(name).stem+'-01')
        with OwnedWorker(python=sys.executable,entry=SOURCE/name,arguments=[],output=folder,memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=600)as worker:job=worker.wait()
        assert natural(job);text=(folder/'stderr.log').read_text();count=re.search(r'Ran (\d+) tests?',text);assert count and 'OK'in text and 'skipped='not in text
        state['tests'].append(dict(name=name,tests_passed=int(count[1]),owned_job=job));save()
    pending=[dict(root='b80d969b',tag='n14',node='RYZEN7-5825U',group=1),dict(root='b80d969b',tag='n08',node='MINIPC',group=2),
        dict(root='b80d969b',tag='n15',node='AQUA3060',group=3),dict(root='63e99adf',tag='n15',node='AQUA3060',group=None)]
    deadline=time.monotonic()+8*3600
    while pending:
        for row in pending[:]:
            pointer=DATA/'Seals'/('qc-'+row['root']+'-'+row['tag']+'-numerical-01')/'pointer.archive.json'
            if not pointer.exists():continue
            try:assert read(pointer)['status']['analysis_complete']is True
            except Exception:row['error']=traceback.format_exc();state['failures'].append(row);pending.remove(row);save();continue
            if row['group']is None:
                entry='Prepare-Server15RetainedMainDispatch.py';folder=CTL/'qualified-science234-retained-publication-01';args=['--producer-root',producer,'--output',str(folder)]
            else:
                entry='Prepare-Server15PeerMainDispatch.py';folder=CTL/('qualified-science234-g'+str(row['group']).zfill(2)+'-publication-01')
                args=['--producer-root',producer,'--output',str(folder),'--group',str(row['group']),'--node',row['node'],
                    '--legacy-handoff',str(CTL/'peer-main232-legacy-handoff-01/result.json')]
            with OwnedWorker(python=sys.executable,entry=SOURCE/entry,arguments=args,output=DATA/'Reviews'/(folder.name+'-job'),
                memory_bytes=2*1024**3,maximum_processes=8,maximum_wall_seconds=3600)as worker:job=worker.wait()
            row.update(owned_job=job,preparation_result=str(folder/'result.json'));pending.remove(row)
            if natural(job)and read(folder/'result.json')['complete']is True:state['publications'].append(row)
            else:row['error']='Preparation failed; partial claims are retained and require explicit review';state['failures'].append(row)
            save()
        state['pending']=pending;save();assert time.monotonic()<deadline,'Admission observation deadline; no automatic model retry'
        if pending:time.sleep(5)
    assert source_closure(SDK)==before
    state.update(complete=not state['failures'],producer_source_commit=producer,compiled_source_unchanged=True,tests_passed=sum(x['tests_passed']for x in state['tests']))
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
