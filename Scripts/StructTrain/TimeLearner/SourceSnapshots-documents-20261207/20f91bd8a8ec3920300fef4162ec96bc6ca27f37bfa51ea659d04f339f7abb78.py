"""Compile one declared replacement test unit against an immutable Linux SDK.

The original object/runtime are read-only. CPU/RAM use the shared Main pool;
output volume reservation uses that same pool when both paths share a device.
No configure, production rebuild or Native test is run by this builder.
"""


def run(request):
    from pathlib import Path
    import os,sys,json,time,traceback,subprocess,shlex,shutil,threading,hashlib
    sys.dont_write_bytecode=True;C=Path(request).resolve(strict=True).parent;q=json.loads((C/'request.json').read_bytes())
    B,A,S,N=map(Path,[q[k]for k in('base','actor','sdk_source','build_output')]);O=B/'readbacks'/q['job_id'];assert not O.exists()and not N.exists();O.mkdir();N.mkdir(parents=True)
    log=(O/'builder.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
    from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,snapshot
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.archive_retirement import snapshot as namespace_snapshot
    main=disk=lease=dl=thread=None;stop=threading.Event();errors=[];begun=time.monotonic()
    def req(v,r):
     if not v:raise ValueError(r)
    def write(n,v):return write_json_record(O/n,v,output_root=O)
    def guard():
     req(not errors and time.monotonic()-begun<1800 and not(C/'cancel.request').exists(),'cold_comparison_build_cancel_wall_or_monitor');req(shutil.disk_usage(B).free>=8*1024**3 and _allocated_output_bytes(O)<=32*1024**2,'cold_comparison_build_metadata_bound');req(shutil.disk_usage(N).free>=32*1024**3 and _allocated_output_bytes(N)<=q['maximum_build_output_bytes'],'cold_comparison_build_home_bound')
     if lease:main.heartbeat(lease['token'],ttl_seconds=1200)
     if dl:disk.heartbeat(dl['token'],ttl_seconds=1200)
    def command(label,args,cwd):
     write(label+'-command.json',dict(arguments=args,cwd=str(cwd),compiler_role_provenance='main owned cgroup; separate compiler loaded-file map unknown'))
     with (N/(label+'.log')).open('xb')as output:
      process=subprocess.Popen(args,cwd=cwd,stdout=output,stderr=subprocess.STDOUT)
      while process.poll()is None:guard();time.sleep(.5)
      rc=process.wait()
     write(label+'-result.json',dict(returncode=rc,log=file_record(N/(label+'.log'))));req(rc==0,'cold_comparison_'+label+'_failed')
    try:
     req(file_record(C/'worker.py')['sha256']==q['worker_sha256']and file_record(C/'controller.py')['sha256']==q['controller_sha256']and file_record(C/'fixture.cpp')['sha256']==q['fixture_sha256'],'cold_comparison_build_controls_changed');req(q['fixture_Git']['path']==q['replaced_fixture_Git']['path']and Path(q['fixture_Git']['path']).name.startswith('Test_PulseLib_')and Path(q['fixture_Git']['path']).suffix=='.cpp','replacement_fixture_declared_test_translation_unit')
     req(file_record(S/q['replaced_fixture_Git']['path'])['sha256']==q['replaced_fixture_Git']['sha256'],'replacement_fixture_source_mismatch')
     actor_before=_source_snapshot(A,q['actor_commit']);source_before=_source_snapshot(S,q['sdk_root_commit']);closure=source_closure(S);req(closure==q['sdk_source_closure'],'cold_comparison_sdk_closure_mismatch')
     req(shutil.disk_usage(N).free>=32*1024**3+q['maximum_build_output_bytes']+q['other_owned_remaining_output_bytes'],'cold_comparison_build_admission');main=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=main if B.stat().st_dev==N.stat().st_dev else Reservations.open_existing(B/'resource-reservations-cadence-os.sqlite3')
     lease=main.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(S,'read'),(Path(q['old_build']),'read'),(Path(q['old_runtime']),'read'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=9*1024**3,disk_bytes=32*1024**2));dl=disk.reserve(q['job_id'],[dict(path=str(N),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=q['maximum_build_output_bytes']));write('reservations.json',dict(main=lease,home=dl));write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
     def watch():
      while not stop.wait(10):
       try:guard()
       except BaseException as e:errors.append(repr(e));import _thread;_thread.interrupt_main();return
     thread=threading.Thread(target=watch,daemon=True);thread.start();guard()
     old=Path(q['old_build']);target=old/'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir';flags=target/'flags.make';link=target/'link.txt';cache=old/'CMakeCache.txt';original={str(p):file_record(p)for p in(flags,link,cache)};values={};oldruntime=Path(q['old_runtime']);runtime_before=namespace_snapshot(oldruntime.parent,[oldruntime.name])
     for line in flags.read_text().splitlines():
      if line.startswith(('CXX_DEFINES = ','CXX_INCLUDES = ','CXX_FLAGS = ')):
       k,v=line.split(' = ',1);values[k]=shlex.split(v)
     req(set(values)=={'CXX_DEFINES','CXX_INCLUDES','CXX_FLAGS'},'cold_comparison_cached_flags_missing')
     args=shlex.split(link.read_text());compiler=Path(args[0]);req(compiler.is_file(),'cold_comparison_compiler_missing');cwd=old/'Tests/Integration/Libraries';inputs={}
     for value in args[1:]:
      if value.startswith('-'):continue
      path=Path(value);path=path if path.is_absolute()else cwd/path
      if path.is_file()and value.endswith(('.o','.a','.so')):inputs[str(path.resolve())]=file_record(path.resolve())
     req(len(inputs)>50,'cold_comparison_old_link_inputs_missing');write('old-link-inputs.json',dict(files=inputs,recipe=original,compiler=file_record(compiler),additional_fixture_Git=q['fixture_Git'],production_library_source_closure=closure))
     runtime=N/'runtime';runtime.mkdir();oldruntime=Path(q['old_runtime']);copied={}
     for path in oldruntime.iterdir():
      if path.name in('NeuroModelerConsole','Test_PulseLib_StorageComponents'):continue
      if path.is_dir():shutil.copytree(path,runtime/path.name)
      else:shutil.copy2(path,runtime/path.name)
      if path.is_file():copied[path.name]=file_record(path)
     obj=N/'replacement-test-fixture.o';compile_args=[str(compiler),*values['CXX_DEFINES'],*values['CXX_INCLUDES'],*values['CXX_FLAGS'],'-I'+str(S/'Tests/Integration/Libraries'),'-c',str(C/'fixture.cpp'),'-o',str(obj)]
     write('progress.json',dict(phase='compile',new_Native_calls=0));command('compile',compile_args,cwd);guard()
     destination=runtime/Path(q['fixture_Git']['path']).stem;req(args.count('-o')==1,'cold_comparison_link_output_ambiguous');args[args.index('-o')+1]=str(destination);replace_indices=[i for i,v in enumerate(args)if v.endswith(Path(q['replaced_fixture_Git']['path']).name+'.o')];req(len(replace_indices)==1,'replacement_fixture_original_object_not_unique');args[replace_indices[0]]=str(obj);write('link-progress.json',dict(phase='link',new_Native_calls=0));command('link',args,cwd)
     for path,record in {**original,**inputs}.items():req(file_record(Path(path))==record,'cold_comparison_frozen_link_input_changed:'+path)
     for name,record in copied.items():req(file_record(oldruntime/name)==record,'cold_comparison_old_runtime_changed:'+name)
     req(namespace_snapshot(oldruntime.parent,[oldruntime.name])==runtime_before,'cold_comparison_old_runtime_namespace_changed')
     req(_source_snapshot(A,q['actor_commit'])==actor_before and _source_snapshot(S,q['sdk_root_commit'])==source_before and source_closure(S)==closure,'cold_comparison_sources_changed')
     manifest=snapshot(S,destination,runtime/'NeuroModelerConsole.ini',cache);manifest['additional_fixture_Git']=q['fixture_Git'];manifest['additional_fixture_source']=file_record(C/'fixture.cpp');manifest['fixture_link_mode']='replace_existing_test_translation_unit';manifest['replaced_fixture_Git']=q['replaced_fixture_Git'];write('test-runtime.json',manifest);guard();write('terminal.json',dict(execution='completed',validity='isolated_replacement_fixture_built_against_frozen_SDK',runtime_manifest=file_record(O/'test-runtime.json'),executable=file_record(destination),sdk_source_closure=closure,additional_fixture_Git=q['fixture_Git'],fixture_compiled=True,Native_gate_passed=False,new_Native_calls=0,original_SDK_and_runtime_unchanged=True,scientific_verdict=None))
    except BaseException as e:
     write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0,no_automatic_retry=True));raise
    finally:
     stop.set()
     if thread:thread.join(timeout=15)
     if dl:disk.release(dl['token'],note='Additional fixture build ended; Native admission separate')
     if lease:main.release(lease['token'],note='Additional fixture build ended; frozen SDK retained')


if __name__ == "__main__":
    import sys
    run(sys.argv[1])
