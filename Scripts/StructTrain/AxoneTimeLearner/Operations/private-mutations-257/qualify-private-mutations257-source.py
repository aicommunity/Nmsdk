"""Verify exact Git scopes and four actual C++ units; no neural models."""
import ast,hashlib,json,os,re,socket,subprocess,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');BASE=Path(r'C:\Projects\nmsdk-axone-sdks\0b08cc3c');ACTIVE=Path(r'C:\Projects\nmsdk-axone-sdks\3cafcc70')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner');OWN=CTL/'private-mutations257-source-01';out=CTL/'private-mutations257-source-qualification-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
assert not out.exists();out.mkdir();os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','');sys.path[:0]=[str(BASE)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(p):return json.loads(Path(p).read_bytes())
def record(p):return dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def git(repo,*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']is True and job['descendants_terminated']is False
state=dict(kind='axone_private_mutation_receipts_source_qualification',finished=False,complete=False,models_executed=False,
    new_physical_tests_executed=0,full_SDK_compiled=False,source_projection_is_not_SDK=True)
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    manifest=read(OWN/'source.json');before=source_closure(BASE);active_before=source_closure(ACTIVE)
    for r in manifest['packs']:
        path=CTL/r['name'];assert record(path)=={k:r[k]for k in('bytes','sha256')}
        with path.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(CACHE/r['repository_path']),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0,done.stderr.decode(errors='replace')
    for r in manifest['files']:
        path=OWN/r['name'];assert record(path)=={k:r[k]for k in('bytes','sha256')};ast.parse(path.read_bytes(),filename=r['name'])
        assert path.read_bytes().replace(b'\r\n',b'\n')==git(CACHE,'show',manifest['root_commit']+':'+r['workspace_path'])
    source=out/'source';source.mkdir();files=[]
    for repo,commit,prefix,destination in[(CACHE,manifest['root_commit'],'Tests/Integration',source),
        (CACHE/'Libraries/Nmsdk-PulseLib',manifest['pulse_commit'],'Core',source/'Libraries/Nmsdk-PulseLib')]:
        entries=[]
        for row in git(repo,'ls-tree','-r','-z',commit,'--',prefix).split(b'\0'):
            if not row:continue
            metadata,name=row.split(b'\t',1);mode,kind,oid=metadata.decode().split();name=name.decode()
            assert kind=='blob'and mode in('100644','100755')and name.startswith(prefix+'/')and'..'not in name.split('/')
            entries.append((oid,name))
        done=subprocess.run([str(GIT),'-C',str(repo),'cat-file','--batch'],input=('\n'.join(oid for oid,_ in entries)+'\n').encode(),capture_output=True,creationflags=0x08000000);assert done.returncode==0
        offset=0
        for oid,name in entries:
            end=done.stdout.index(b'\n',offset);header=done.stdout[offset:end].decode().split();assert header[:2]==[oid,'blob']
            size=int(header[2]);offset=end+1;raw=done.stdout[offset:offset+size];offset+=size;assert done.stdout[offset:offset+1]==b'\n';offset+=1
            assert hashlib.sha1(b'blob '+str(size).encode()+b'\0'+raw).hexdigest()==oid
            path=destination/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
            files.append(dict(path=path.relative_to(source).as_posix(),blob=oid,**record(path)))
        assert offset==len(done.stdout)
    (out/'source-files.json').write_text(json.dumps(files,indent=2)+'\n')
    protocol=json.loads(git(CACHE/'Bin','show',manifest['bin_commit']+':Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-private-mutation-receipts-source-v1.json'))
    for r in protocol['source_records']:
        raw=(source/r['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
        assert dict(canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest())=={k:r[k]for k in('canonical_lf_bytes','canonical_lf_sha256')}
    tests=[]
    for filename,suite,count in [('AxonePrivateMutationManagedChecks.inc','AxonePrivateMutationManagedCheck',8),('AxonePrivateMutationLocalChecks.inc','AxonePrivateMutationLocalCheck',2)]:
        names=re.findall(r'TEST_F\('+suite+r',\s*(\w+)\)',(source/'Tests/Integration/Support'/filename).read_text())
        assert len(names)==len(set(names))==count;tests.extend(suite+'.'+name for name in names)
    assert tests==protocol['physical_tests_declared']
    for filename,suite,count in [('AxoneArborFeedbackCohortChecks.inc','AxoneArborFeedbackCohortCheck',23),('AxoneArborTrainingCohortChecks.inc','AxoneArborTrainingCohortCheck',15),('AxoneArborTrainingBindingChecks.inc','AxoneArborTrainingBindingCheck',14)]:
        assert len(re.findall(r'TEST_F\('+suite+r',\s*(\w+)\)',(source/'Tests/Integration/Support'/filename).read_text()))==count
    assert protocol['runtime_execution_allowed']is False and protocol['actual_translation_units_syntax_required']==4
    state.update(root_commit=manifest['root_commit'],pulse_commit=manifest['pulse_commit'],bin_commit=manifest['bin_commit'],
        source_files_verified=len(files),new_physical_tests_declared=10,existing_cohort_tests_required=15,existing_single_attachment_tests_required=14,
        phase='four_actual_translation_units_syntax');save()
    with OwnedWorker(python=sys.executable,entry=OWN/'compile-private-mutations257-syntax.py',arguments=[],output=DATA/'Reviews/private-mutations257-syntax-01',
        memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=3600)as worker:job=worker.wait()
    state['syntax_owned_job']=job;save();syntax=read(DATA/'Reviews/private-mutations257-syntax-01/syntax.json');state['syntax_result']=syntax;save()
    assert syntax['complete']and syntax['syntax_files_checked']==4 and len(syntax['commands'])==4 and all(r['returncode']==0 for r in syntax['commands'])
    assert natural(job)and source_closure(BASE)==before and source_closure(ACTIVE)==active_before
    assert all(record(source/r['path'])=={k:r[k]for k in('bytes','sha256')}for r in files)
    state.update(complete=True,actual_translation_units_syntax_checked=4,frozen_SDKs_unchanged=True,source_projection_unchanged=True,
        phase='full_build_and_real_163_foundation_feedback_receipt_tests_still_required')
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
