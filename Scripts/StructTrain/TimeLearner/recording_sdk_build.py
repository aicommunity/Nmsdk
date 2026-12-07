"""One frozen recording SDK build in an owned cgroup and existing host registry.

No package installation, existing checkout update, cleanup or native experiment.
All source projections and tools are supplied explicitly in the bound request.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import traceback

from .native_evidence import load,load_json,require
from .resource_reservations import Reservations
from .git_source_restore import restore_repository
from .runtime import source_closure,file_record,snapshot
from .owned_python_job import _allocated_output_bytes,_source_snapshot


def build(request_path):
    request_path=Path(request_path).resolve(strict=True);q=load(request_path)
    require(q['kind']=='nmsdk_recording_sdk_build' and q['schema_version']==1,'recording_sdk_request')
    base=Path(q['execution_root']).resolve(strict=True)
    require(base in (Path('/home/user/timelearner-refactor'),Path('/media/user/Data/TimeLearnerRefactor'),
                    Path('/home/user/Nmsdk-experiments')),
            'recording_sdk_worker_root')
    require(request_path.parent.parent==base/'controls','recording_sdk_controls')
    identity=q['job_id'];require(request_path.parent.name==identity and
        all(c.isalnum() or c in '-_' for c in identity),'recording_sdk_job_id')
    source=base/('source-'+identity);cache=base/('build-'+identity);runtime=base/('runtime-'+identity)
    output=base/'readbacks'/identity;actor=Path(q['actor']).resolve(strict=True)
    packets=Path(q['packet_root']).resolve(strict=True);framework=Path(q['gtest_source']).resolve(strict=True)
    require(not any(p.exists() for p in (source,cache,runtime,output)),'recording_sdk_output_exists')
    require(q['minimum_free_bytes']>=1024**3 and q['maximum_new_bytes']>0 and
            q['memory_bytes']>0,'recording_sdk_budget')
    require(type(q['parallel_jobs']) is int and 1<=q['parallel_jobs']<=2,'recording_sdk_parallel_limit')
    os.nice(10)
    os.sched_setaffinity(0,{max(os.sched_getaffinity(0))})
    for role,record in q['tools'].items():
        require(file_record(Path(record['path']))==record,'recording_sdk_tool_changed:'+role)
    require(set(q['tools'])=={'cmake','compiler','build_tool'} and
            q['generator'] in ('Ninja','Unix Makefiles') and type(q['qt_major']) is int and q['qt_major'] in (5,6),
            'recording_sdk_tools')
    require(file_record(request_path.parent/'sources.json')['sha256']==q['sources_sha256'],'recording_sdk_sources_changed')
    declarations=load_json(request_path.parent/'sources.json')
    require(type(declarations) is list and len(declarations)==8 and {r['relative'] for r in declarations}==
        {'root','Rdk','Bin','Libraries/Rdk-BasicLib','Libraries/Rdk-CvBasicLib',
         'Libraries/Rdk-HardwareLib','Libraries/Nmsdk-MotionControlLib','Libraries/Nmsdk-PulseLib'},
         'recording_sdk_source_roles')
    output.mkdir();lease=None;registry=None;stop=threading.Event();errors=[];thread=None
    own=Path('/proc/self/cgroup').read_text().strip().split(':',2)[2]
    unit=Path(own).name
    require(unit.startswith('timelearner-') and unit.endswith('.service'),'recording_sdk_containment_required')
    def write(name,value):
        with (output/name).open('x',encoding='utf-8') as stream:
            json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')
    def namespace(root):
        result={}
        for parent,children,files in os.walk(root):
            children[:]=[n for n in children if n!='.git']
            for name in children+files:
                path=Path(parent)/name
                require(not path.is_symlink(),'recording_sdk_source_symlink')
            for name in files:
                if name=='.git':continue
                path=Path(parent)/name;row=file_record(path)
                result[path.relative_to(root).as_posix()]=dict(size=row['size'],sha256=row['sha256'])
        return result
    def guard():
        used=sum(_allocated_output_bytes(p) for p in (source,cache,runtime,output) if p.exists())
        require(used<=q['maximum_new_bytes'],'recording_sdk_output_budget')
        require(shutil.disk_usage(base).free>=q['minimum_free_bytes'],'recording_sdk_disk_floor')
        if lease is not None:
            registry.heartbeat(lease['token'],ttl_seconds=14400)
    def watch():
        while not stop.wait(10):
            try:guard()
            except BaseException as error:
                errors.append(str(error));write('resource-limit.json',dict(error=str(error),only_owned_unit_stopped=True))
                subprocess.run(['systemctl','--user','kill','--kill-whom=all','--signal=SIGTERM',unit],check=True)
                return
    def command(name,arguments,timeout):
        write(name+'-command.json',dict(arguments=arguments))
        with (output/(name+'.log')).open('xb') as log:
            process=subprocess.Popen(arguments,stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,
                                     env={**os.environ,'TMPDIR':str(cache/'tmp')})
            try:code=process.wait(timeout=timeout)
            except BaseException:
                process.kill();process.wait();raise
        write(name+'-result.json',dict(returncode=code));require(code==0,'recording_sdk_'+name+'_failed')
        guard()
    try:
        write('owner.json',dict(pid=os.getpid(),unit=unit,request=file_record(request_path),native_experiment=False,
                               cpu_affinity=sorted(os.sched_getaffinity(0)),nice=os.nice(0)))
        before_actor=_source_snapshot(actor,q['actor_commit'])
        registry=Reservations.open_existing(base/'resource-reservations.sqlite3')
        policy=registry.inspect();demands=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['maximum_new_bytes'])
        require(all(demands[k]<=policy['capacity'][k] for k in demands),'recording_sdk_registry_capacity')
        require(shutil.disk_usage(base).free>=q['minimum_free_bytes']+q['maximum_new_bytes'],'recording_sdk_disk_admission')
        lease=registry.reserve(identity,[dict(path=str(p),access=a) for p,a in
            [(request_path.parent,'read'),(packets,'read'),(framework,'read'),(actor,'read'),
             (source,'write'),(cache,'write'),(runtime,'write'),(output,'write')]],
            ttl_seconds=14400,demands=demands)
        write('reservation.json',lease);thread=threading.Thread(target=watch,daemon=True);thread.start()
        for role in declarations:
            target=source if role['relative']=='root' else source/role['relative']
            restore_repository(target,role['projection'],packets);guard()
        closure=source_closure(source);write('source-closure.json',closure)
        source_before=namespace(source);write('source-namespace.json',source_before)
        framework_before={p.relative_to(framework).as_posix():file_record(p) for p in framework.rglob('*') if p.is_file()}
        cache.mkdir();(cache/'tmp').mkdir()
        cmake=q['tools']['cmake']['path']
        args=[cmake,'-S',str(source),'-B',str(cache),'-G',q['generator'],
            '-DCMAKE_MAKE_PROGRAM='+q['tools']['build_tool']['path'],'-DCMAKE_CXX_COMPILER='+q['tools']['compiler']['path'],
            '-DCMAKE_BUILD_TYPE=Release','-DNMSDK_BUILD_PARALLEL_JOBS='+str(q['parallel_jobs']),'-DNMSDK_DEPLOY_ROOT='+str(runtime),
            '-DCMAKE_AUTOGEN_PARALLEL=1',
            '-DNMSDK_RESOURCE_ROOT='+str(source/'Bin'),'-DBUILD_TESTING=ON','-DQT_MAJOR='+str(q['qt_major']),
            '-DFETCHCONTENT_SOURCE_DIR_GOOGLETEST='+str(framework),'-DFETCHCONTENT_UPDATES_DISCONNECTED=ON',
            '-DCMAKE_EXPORT_COMPILE_COMMANDS=ON','-DNMSDK_FORCE_QT_FROM_VCPKG=OFF','-DNO_MOTION_CONTROL=ON',
            '-DRDK_LLM_BUILD_EMBEDDED=OFF','-DRDK_UNICODE_RUN=OFF']
        args+=['-DRDK_USE_'+name+'=OFF' for name in ('CUDA','DARKNET','LLM','MATLAB','ODESOLVER','OPENCV','PYTHON','SQL','TENSORFLOW')]
        command('configure',args,1800)
        command('build',[cmake,'--build',str(cache),'--target','NeuroModelerConsole','Test_PulseLib_StorageComponents',
                         '--parallel',str(q['parallel_jobs'])],10800)
        require(source_closure(source)==closure,'recording_sdk_source_changed')
        require(namespace(source)==source_before,'recording_sdk_physical_namespace_changed')
        require(_source_snapshot(actor,q['actor_commit'])==before_actor,'recording_sdk_actor_changed')
        require({p.relative_to(framework).as_posix():file_record(p) for p in framework.rglob('*') if p.is_file()}==framework_before,
                'recording_sdk_framework_changed')
        for target in ('NeuroModelerConsole','Test_PulseLib_StorageComponents'):
            write(target+'-runtime.json',snapshot(source,runtime/target,runtime/'NeuroModelerConsole.ini',cache/'CMakeCache.txt'))
        write('terminal.json',dict(execution='completed',full_sdk_built=True,native_tests_executed=False,
                                  scientific_verdict=None,monitor_errors=errors))
    except BaseException as error:
        write('failure.json',dict(error=str(error),traceback=traceback.format_exc(),monitor_errors=errors,scientific_verdict=None))
        raise
    finally:
        stop.set()
        if thread is not None:thread.join(timeout=15)
        pids=(Path('/sys/fs/cgroup')/own.lstrip('/')/'cgroup.procs').read_text().split()
        if lease is not None and set(map(int,pids))=={os.getpid()}:
            registry.release(lease['token'],note='recording SDK build and synchronous compiler children closed')


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--request',type=Path,required=True)
    build(parser.parse_args(argv).request)


if __name__=='__main__':
    main()
