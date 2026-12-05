import ast,hashlib,json,os,subprocess,sys,traceback
from pathlib import Path
ctl=Path(r'C:\Projects\nmsdk-axone-control');data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
cache=Path(r'C:\Projects\nmsdk-axone-timelearner');config=json.loads((ctl/'main-peer-host-source223.json').read_bytes());root=config['root']
out=ctl/'main-peer-host-223-owner-04';assert not out.exists();out.mkdir()
state=dict(kind='axone_main_peer_host_source_owner',root_commit=root,finished=False,complete=False,models_executed=False,phase='source_transport')
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
os.environ['PATH']=str(Path(git).parent)+os.pathsep+os.environ.get('PATH','')
try:
    with(out/'git.stdout.log').open('wb')as stdout,(out/'git.stderr.log').open('wb')as stderr:
        failed=json.loads((ctl/'main-peer-host-223-owner-01/result.json').read_bytes())
        assert failed['finished']and not failed['complete']and failed['phase']=='source_transport'and 'owned_job'not in failed
        supplement=ctl/'root-missing-37133-01.pack'
        assert hashlib.sha256(supplement.read_bytes()).hexdigest()=='2564e86c888806a49e4da78e38e49617a8a67fc48141e30d06f440657f2b7356'
        bare=ctl/'arbor-source-refresh-transport-01/root.git'
        with supplement.open('rb')as stream:
            subprocess.run([git,'--git-dir',str(bare),'index-pack','--stdin'],stdin=stream,stdout=stdout,stderr=stderr,check=True)
        for name,path in [('root',''),('bin','Bin')]:
            bare=ctl/'arbor-source-refresh-transport-01'/(name+'.git')
            object_name=subprocess.check_output([git,'-C',str(cache/path),'rev-parse','--git-path','objects'],creationflags=0x08000000).decode().strip()
            object_path=Path(object_name);objects=(object_path if object_path.is_absolute()else cache/path/object_path).resolve(strict=True)
            if not objects.is_dir():raise ValueError('cache_objects_missing')
            target=(bare/'objects').resolve(strict=True)
            def check_graph(current,seen):
                assert current!=target,'alternate_object_cycle'
                if current in seen:return
                seen.add(current);alternates=current/'info/alternates'
                if alternates.exists():
                    for value in alternates.read_text().splitlines():
                        p=Path(value);p=(p if p.is_absolute()else current/p).resolve(strict=True)
                        check_graph(p,seen)
            check_graph(objects,set())
            alt=target/'info/alternates';expected=str(objects)+'\n'
            if alt.exists():
                existing=alt.read_text()
                assert not existing.strip()or existing==expected,'nonempty_existing_alternates_not_replaced'
                if existing!=expected:alt.write_text(expected)
            else:alt.write_text(expected)
            subprocess.run([git,'--git-dir',str(bare),'config','uploadpack.allowFilter','true'],stdout=stdout,stderr=stderr,check=True)
            subprocess.run([git,'--git-dir',str(bare),'config','uploadpack.allowReachableSHA1InWant','true'],stdout=stdout,stderr=stderr,check=True)
        for row in config['packs']:
            pack=ctl/row['name'];assert hashlib.sha256(pack.read_bytes()).hexdigest()==row['sha256']
            bare=ctl/'arbor-source-refresh-transport-01'/(row['repo']+'.git');branch='work/axone_timelearner/223-peer-main-native';ref='refs/heads/'+branch
            with pack.open('rb')as stream:subprocess.run([git,'--git-dir',str(bare),'index-pack','--stdin'],stdin=stream,stdout=stdout,stderr=stderr,check=True)
            current=subprocess.run([git,'--git-dir',str(bare),'rev-parse','--verify',ref],stdout=subprocess.PIPE,stderr=stderr)
            previous=current.stdout.decode().strip()if current.returncode==0 else'0'*40
            assert previous in('0'*40,row['head'])
            if previous!=row['head']:
                subprocess.run([git,'--git-dir',str(bare),'update-ref',ref,row['head'],previous],stdout=stdout,stderr=stderr,check=True)
            repo=cache/('Bin'if row['repo']=='bin'else'Libraries/Nmsdk-PulseLib'if row['repo']=='pulse'else'')
            subprocess.run([git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),'fetch','--no-recurse-submodules',
                'origin',ref+':refs/remotes/origin/'+branch],stdout=stdout,stderr=stderr,check=True)
    name='Prepare-Server15MainPeerHostSource.py'
    raw=subprocess.check_output([git,'-C',str(cache),'show',root+':Scripts/StructTrain/AxoneTimeLearner/'+name],creationflags=0x08000000)
    ast.parse(raw);entry=out/name;entry.write_bytes(raw)
    sys.path.insert(0,r'C:\Projects\nmsdk-axone-sdks\0af2f8e0')
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    state['phase']='actual_source_declaration_qualification';save()
    with OwnedWorker(python=sys.executable,entry=entry,
        arguments=['--root-commit',root,'--output',str(ctl/'main-peer-host-223-source-01')],
        output=data/'Reviews/main-peer-host-223-source-01',memory_bytes=2*1024**3,
        maximum_processes=16,maximum_wall_seconds=600)as worker:job=worker.wait()
    state['owned_job']=job;save()
    assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0
    assert job['all_processes_closed']and not job['descendants_terminated']
    result=json.loads((ctl/'main-peer-host-223-source-01/result.json').read_bytes())
    assert result['complete']and result['cpp_cases_declared']==33 and result['scientific_conditions_preserved']==260
    state.update(complete=True,phase='declarations_ready_native_compilation_pending')
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
