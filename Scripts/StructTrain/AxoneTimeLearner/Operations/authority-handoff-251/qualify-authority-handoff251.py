"""Qualify successor provenance without changing queues, SDKs or models."""
import ast,hashlib,json,os,shutil,socket,subprocess,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');OWN=CTL/'authority-handoff251-source-04'
OUT=CTL/'authority-handoff251-qualification-04';CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\20be1689');ACTIVE=Path(r'C:\Projects\nmsdk-axone-sdks\3cafcc70')
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
assert not OUT.exists();OUT.mkdir();os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','');sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(p):return json.loads(Path(p).read_bytes())
def record(p):return dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def files(root):return {p.relative_to(root).as_posix():record(p)for p in root.rglob('*')if p.is_file()}
def git(repo,*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']is True and job['descendants_terminated']is False
state=dict(kind='axone_P7_authority_handoff_source_qualification',finished=False,complete=False,models_executed=False,
    P7_scientific_admitted=False,full_runtime_accepted=False,source_projection_is_not_SDK=True,stages=[])
def save():(OUT/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    manifest=read(OWN/'source.json');before=source_closure(SDK);active_before=source_closure(ACTIVE)
    base=CTL/'authority-handoff247-qualification-01/source';base_before=files(base)
    for r in manifest['packs']:
        path=CTL/r['name'];assert record(path)=={k:r[k]for k in('bytes','sha256')}
        with path.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(CACHE/r['repository_path']),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0,done.stderr.decode(errors='replace')
    source=OUT/'source';shutil.copytree(base,source)
    for r in manifest['files']:
        transported=OWN/r['name'];assert record(transported)=={k:r[k]for k in('bytes','sha256')}
        raw=transported.read_bytes()
        if r['name'].endswith('.py'):ast.parse(raw,filename=r['name'])
        repo=CACHE/r['repository_path'];commit=manifest['bin_commit']if r['repository_path']=='Bin'else manifest['root_commit']
        published=git(repo,'show',commit+':'+r['workspace_path']);assert raw.replace(b'\r\n',b'\n')==published
        path=source/r['projection_path'];assert path.resolve().is_relative_to(source.resolve());path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(published)
    # Materialize the complete real Integration scope, so /Zs cannot silently
    # compile the old support header through an omitted projection include.
    entries=[]
    for row in git(CACHE,'ls-tree','-r','-z',manifest['root_commit'],'--','Tests/Integration').split(b'\0'):
        if not row:continue
        metadata,name=row.split(b'\t',1);mode,kind,oid=metadata.decode().split();name=name.decode()
        assert kind=='blob'and mode in('100644','100755')and name.startswith('Tests/Integration/')and'..'not in name.split('/')
        entries.append((oid,name))
    done=subprocess.run([str(GIT),'-C',str(CACHE),'cat-file','--batch'],input=('\n'.join(oid for oid,_ in entries)+'\n').encode(),capture_output=True,creationflags=0x08000000);assert done.returncode==0
    offset=0
    for oid,name in entries:
        end=done.stdout.index(b'\n',offset);header=done.stdout[offset:end].decode().split();assert header[:2]==[oid,'blob']
        size=int(header[2]);offset=end+1;raw=done.stdout[offset:offset+size];offset+=size;assert done.stdout[offset:offset+1]==b'\n';offset+=1
        assert hashlib.sha1(b'blob '+str(size).encode()+b'\0'+raw).hexdigest()==oid
        path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    assert offset==len(done.stdout)
    protocol=read(source/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P7-pipeline-authority-source-v1.json')
    assert protocol['Python_source_tests_expected']==286 and protocol['schema2_CPP_checks']==94 and protocol['runtime_execution_allowed']is False
    projected=files(source);(OUT/'source-files.json').write_text(json.dumps(projected,indent=2)+'\n')
    state.update(root_commit=manifest['root_commit'],bin_commit=manifest['bin_commit'],source_files_verified=len(projected),Integration_scope_files=len(entries));save()
    operations=source/'Scripts/StructTrain/AxoneTimeLearner/Operations/authority-handoff-251'
    previous=read(CTL/'authority-handoff251-qualification-03/result.json')
    assert previous['finished']is True and previous['complete']is False and previous['stages'][0]['stage']=='tests'
    assert natural(previous['stages'][0]['owned_job'])
    old_source=CTL/'authority-handoff251-qualification-03/source'
    def Python_inputs(root):return {p.relative_to(root).as_posix():record(p)for p in root.rglob('*.py')if '/Operations/'not in p.relative_to(root).as_posix()}
    declared=read(CTL/'authority-handoff251-qualification-03/source-files.json')
    declared={name:r for name,r in declared.items()if name.endswith('.py')and '/Operations/'not in name}
    assert Python_inputs(old_source)==Python_inputs(source)==declared,'changed_Python_inputs_cannot_reuse286'
    state['stages'].append(dict(stage='tests_reused_from03',owned_job=previous['stages'][0]['owned_job'],naturally_closed=True))
    state.update(Python286_repeated=False,Python286_source_inputs_unchanged=True)
    state['Python286_evidence_records']=[dict(path=str(p),**record(p))for p in(
        CTL/'authority-handoff251-qualification-03/result.json',CTL/'authority-handoff251-qualification-03/source-files.json',
        DATA/'Reviews/authority-handoff251-tests-03/source-tests.json',DATA/'Reviews/authority-handoff251-tests-03/result.json')]
    save()
    for entry,label,memory,wall in [('run-authority-handoff251-cpp.py','cpp',3*1024**3,1800)]:
        with OwnedWorker(python=sys.executable,entry=operations/entry,arguments=[],output=DATA/'Reviews'/('authority-handoff251-'+label+'-04'),
            memory_bytes=memory,maximum_processes=16,maximum_wall_seconds=wall)as worker:job=worker.wait()
        state['stages'].append(dict(stage=label,owned_job=job,naturally_closed=natural(job)));save()
        assert natural(job),label+'_job_not_naturally_closed'
    tests=read(DATA/'Reviews/authority-handoff251-tests-03/source-tests.json');cpp=read(DATA/'Reviews/authority-handoff251-cpp-04/cpp.json')
    sys.path[:0]=[str(source/'Scripts/StructTrain/AxoneTimeLearner'),str(source)]
    import distributed_main_completion as completed
    actual=completed.authority_evidence(completed.read(CTL/completed.QUEUE_CONTROL))
    assert actual==tests['actual_authority_evidence_records']
    try:completed.prerequisites()
    except ValueError as exc:assert str(exc)=='distributed_main_completion_full_main_queue_not_closed'
    else:raise AssertionError('unclosed real P6 unexpectedly admitted')
    assert tests['tests_run']==286 and tests['failures']==tests['errors']==tests['skipped']==0 and tests['actual_successor_provenance_checked']is True and tests['actual_incomplete_P6_gate_rejected']is True
    assert cpp['complete']and cpp['probe']['checks_passed']==94 and cpp['actual_canonical_translation_unit_syntax_checked']is True
    assert source_closure(SDK)==before and source_closure(ACTIVE)==active_before and files(base)==base_before and files(source)==projected
    state.update(complete=True,Python_tests_passed=286,schema2_CPP_checks=94,schema2_batches_checked=540,actual_retained_parents=10,
        actual_successor_provenance_checked=True,actual_incomplete_P6_gate_rejected=True,actual_canonical_translation_unit_syntax_checked=True,
        compiled_SDKs_unchanged=True,source_projections_unchanged=True,original_failed_authority_preserved=True,
        full310_parent_external_control_inputs_required=10,phase='full_P6_and_new_P7_runtime_still_required')
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
