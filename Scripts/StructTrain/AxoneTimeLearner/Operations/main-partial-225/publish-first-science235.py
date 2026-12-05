"""Publish exact prepared configs in Git with a private index, then issue receipts."""
import hashlib,json,os,re,socket,sys,time,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');EXCHANGE=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');SOURCE=CTL/'qualified-science234-source-01';OWN=CTL/'configuration-publication235-source-01';out=CTL/'qualified-science235-publication-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir();(out/'indices').mkdir();sys.dont_write_bytecode=True;sys.path[:0]=[str(OWN),str(SDK)];os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','')
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
import config_git_publication as pub
state=dict(kind='axone_first_scientific_configuration_git_publication',finished=False,complete=False,models_executed=False,publications=[],failures=[])
def read(p):return json.loads(Path(p).read_bytes())
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
save()
try:
    manifest=read(OWN/'source.json')
    for r in manifest['files']:
        raw=(OWN/r['name']).read_bytes();assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256']
    with OwnedWorker(python=sys.executable,entry=OWN/'test_config_git_publication.py',arguments=[],output=DATA/'Reviews/configuration235-private-index-tests-01',
        memory_bytes=1024**3,maximum_processes=16,maximum_wall_seconds=600)as worker:job=worker.wait()
    state['test_owned_job']=job;save();assert natural(job)
    text=(DATA/'Reviews/configuration235-private-index-tests-01/stderr.log').read_text();assert re.search(r'Ran 3 tests',text)and 'OK'in text
    state['tests_passed']=3;save()
    parent='4d2f2e844f1c6132a247d742512bb168e9383b78';branch='refs/heads/work/axone_timelearner/235-main-peer-dispatch'
    pending=[(1,'n14'),(2,'n08'),(3,'n15'),(None,'n15')];deadline=time.monotonic()+8*3600
    ready=EXCHANGE/'Control/first-science235-publications-v1';ready.mkdir()
    while pending:
        for group,tag in pending[:]:
            key='retained'if group is None else'g'+str(group).zfill(2)
            prepared=CTL/('qualified-science234-retained-publication-01'if group is None else'qualified-science234-'+key+'-publication-01')
            if not(prepared/'result.json').exists():continue
            prepared_value=read(prepared/'result.json')
            if prepared_value.get('complete')is not True:continue
            directory=EXCHANGE/'Control'/('retained-main-tails-230-01'if group is None else'peer-main-b80d969b-'+key+'-'+tag+'-01')
            index=read(directory/'index.json');rows=index['contracts'];assert len(rows)==10
            prefix='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/execution/'+('retained-main-tails-v1/'if group is None else'peer-main-dispatch-v1/'+key+'/')
            names=['index.json',*[r['filename']for r in rows]];assert len(set(names))==11
            files={prefix+name:(directory/name).read_bytes()for name in names}
            row=dict(group_ordinal=group,node_tag=tag,contract_directory=str(directory),models_executed=False)
            try:
                published=pub.publish(GIT,Path(r'C:\Projects\nmsdk-axone-timelearner\Bin'),parent,branch,files,out/'indices'/(key+'.index'),
                    'Publish ten first scientific '+key+' execution contracts with unchanged inputs and permanent identities')
                parent=published['bin_commit'];row.update(published)
                if group is not None:
                    with OwnedWorker(python=sys.executable,entry=SOURCE/'Read-Server15PeerMainPublication.py',
                        arguments=['--contract-directory',str(directory),'--bin-commit',parent],output=DATA/'Reviews'/('science235-'+key+'-publication-receipt-01'),
                        memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=600)as worker:job=worker.wait()
                    row['receipt_owned_job']=job;assert natural(job)
                    assert read(directory/'publication.json')['bin_commit']==parent
                row.update(complete=True,producer_source_commit=manifest['producer_source_commit'],synchronized_to_origin=False)
                with(ready/(key+'-'+tag+'.json')).open('x')as f:json.dump(row,f,indent=2);f.write('\n')
                state['publications'].append(row)
            except Exception:row['error']=traceback.format_exc();state['failures'].append(row)
            pending.remove((group,tag));state['last_bin_commit']=parent;save()
        state['pending']=[dict(group=g,node=t)for g,t in pending];save();assert time.monotonic()<deadline,'Publication deadline; no models are restarted'
        if pending:time.sleep(5)
    state['complete']=not state['failures']
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
