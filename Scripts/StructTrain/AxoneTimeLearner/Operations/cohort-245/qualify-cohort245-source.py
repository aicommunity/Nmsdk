"""Verify exact source scopes and syntax on .15 without changing any SDK."""
import ast,ctypes,hashlib,json,os,re,socket,subprocess,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
BASE=Path(r'C:\Projects\nmsdk-axone-sdks\0b08cc3c');ACTIVE=Path(r'C:\Projects\nmsdk-axone-sdks\3cafcc70')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner');OWN=CTL/'cohort245-source-01';out=CTL/'cohort245-source-qualification-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
assert not out.exists();out.mkdir();os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','');sys.path[:0]=[str(BASE)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(p):return json.loads(Path(p).read_bytes())
def record(p):return dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']is True and job['descendants_terminated']is False
state=dict(kind='axone_controller_cohort_source_qualification',finished=False,complete=False,models_executed=False,
    cohort_physical_tests_executed=0,full_SDK_compiled=False,source_projection_is_not_SDK=True,phase='source_transport')
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    manifest=read(OWN/'source.json');before=source_closure(BASE);active_before=source_closure(ACTIVE)
    assert all(v['status']==''for v in before.values())and all(v['status']==''for v in active_before.values())
    for r in manifest['packs']:
        path=CTL/r['name'];assert record(path)=={k:r[k]for k in('bytes','sha256')}
        repo=CACHE/r['repository_path']
        with path.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0,done.stderr.decode(errors='replace')
    for r in manifest['files']:
        path=OWN/r['name'];assert record(path)=={k:r[k]for k in('bytes','sha256')};ast.parse(path.read_bytes(),filename=r['name'])
        published=subprocess.check_output([str(GIT),'-C',str(CACHE),'show',manifest['root_commit']+':'+r['workspace_path']],creationflags=0x08000000)
        assert path.read_bytes().replace(b'\r\n',b'\n')==published
    source=out/'source';source.mkdir();files=[]
    for repo,commit,prefix,destination in[(CACHE,manifest['root_commit'],'Tests/Integration',source),
        (CACHE/'Libraries/Nmsdk-PulseLib',manifest['pulse_commit'],'Core',source/'Libraries/Nmsdk-PulseLib')]:
        rows=subprocess.check_output([str(GIT),'-C',str(repo),'ls-tree','-r','-z',commit,'--',prefix],creationflags=0x08000000).split(b'\0');entries=[]
        for row in rows:
            if not row:continue
            meta,name=row.split(b'\t',1);mode,kind,oid=meta.decode().split();name=name.decode('utf-8')
            assert kind=='blob'and mode in('100644','100755')and name.startswith(prefix+'/')and'..'not in name.split('/')
            entries.append((oid,name))
        command=[str(GIT),'-C',str(repo),'cat-file','--batch'];payload=('\n'.join(oid for oid,_ in entries)+'\n').encode()
        done=subprocess.run(command,input=payload,capture_output=True,timeout=240,creationflags=0x08000000);assert done.returncode==0
        offset=0
        for oid,name in entries:
            end=done.stdout.index(b'\n',offset);header=done.stdout[offset:end].decode().split();assert header[:2]==[oid,'blob']
            size=int(header[2]);offset=end+1;raw=done.stdout[offset:offset+size];offset+=size
            assert done.stdout[offset:offset+1]==b'\n';offset+=1
            assert hashlib.sha1(b'blob '+str(size).encode()+b'\0'+raw).hexdigest()==oid
            path=destination/name;assert path.resolve().is_relative_to(source.resolve());path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
            files.append(dict(path=path.relative_to(source).as_posix(),blob=oid,**record(path)))
        assert offset==len(done.stdout)
    write=lambda p,v:p.write_text(json.dumps(v,indent=2)+'\n')
    write(out/'source-files.json',files)
    protocol=json.loads(subprocess.check_output([str(GIT),'-C',str(CACHE/'Bin'),'show',manifest['bin_commit']+':Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-controller-cohort-source-v1.json'],creationflags=0x08000000))
    for r in protocol['source_records']:
        raw=(source/r['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
        assert dict(canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest())=={k:r[k]for k in('canonical_lf_bytes','canonical_lf_sha256')}
    tests=re.findall(r'TEST_F\(AxoneArborTrainingCohortCheck,\s*(\w+)\)',(source/'Tests/Integration/Support/AxoneArborTrainingCohortChecks.inc').read_text())
    baseline=re.findall(r'TEST_F\(AxoneArborTrainingBindingCheck,\s*(\w+)\)',(source/'Tests/Integration/Support/AxoneArborTrainingBindingChecks.inc').read_text())
    assert len(tests)==len(set(tests))==15 and['AxoneArborTrainingCohortCheck.'+name for name in tests]==protocol['physical_tests_declared']
    assert len(baseline)==14 and protocol['existing_single_attachment_tests_required']==14 and protocol['runtime_execution_allowed']is False
    state.update(root_commit=manifest['root_commit'],pulse_commit=manifest['pulse_commit'],bin_commit=manifest['bin_commit'],
        source_files_verified=len(files),new_physical_tests_declared=15,existing_single_attachment_tests_still_declared=14,phase='actual_two_translation_unit_syntax');save()
    with OwnedWorker(python=sys.executable,entry=OWN/'compile-cohort245-syntax.py',arguments=[],output=DATA/'Reviews/cohort245-syntax-01',
        memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=1200)as worker:job=worker.wait()
    state['syntax_owned_job']=job;save();syntax=read(DATA/'Reviews/cohort245-syntax-01/syntax.json');state['syntax_result']=syntax;save()
    assert syntax['complete']and syntax['syntax_files_checked']==2 and all(r['returncode']==0 for r in syntax['commands'])
    assert natural(job)and source_closure(BASE)==before and source_closure(ACTIVE)==active_before
    assert files==[dict(path=r['path'],blob=r['blob'],**record(source/r['path']))for r in files]
    state.update(complete=True,actual_translation_units_syntax_checked=2,frozen_SDKs_unchanged=True,source_projection_unchanged=True,
        phase='physical_tests_full_build_and_interleaving_still_required')
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
