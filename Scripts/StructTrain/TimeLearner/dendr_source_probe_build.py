"""Build the source-only fixture against closed, unchanged study SDK libraries.

The failed full fixture build and its source/cache/runtime remain read-only.
Only four fixture translation units are compiled into a new owned cache and
executable. The missing QJsonObject include is supplied explicitly to that
fixture command, as in the corrected repository source. All linked production
libraries retain their exact bytes and full original source provenance.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import shlex
import shutil
import subprocess
import sys
import threading
import traceback

BASE=Path('/home/user/dendr-timelearner2')
HOST=Path('/home/user/timelearner-refactor')
PRIMARY=Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
GIB=1024**3


def write(path,value):
    with Path(path).open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')


def run(controls):
    controls=Path(controls).resolve(strict=True);q=json.loads((controls/'request.json').read_bytes())
    assert sys.platform=='linux' and controls.parent==BASE/'controls'
    assert q['kind']=='dendr_timelearner2_source_probe_build' and q['schema_version'] in (1,2)
    assert q['job_id']==controls.name and q['unit']=='dendr-timelearner2-'+controls.name
    group=Path('/proc/self/cgroup').read_text().strip().split(':',2)[2]
    assert group.endswith('/'+q['unit']+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']
    old_sdk=BASE/'sdk/native-sdk-20261207-a4';old_output=BASE/'readbacks/native-sdk-20261207-a4'
    sdk=old_sdk if q['schema_version']==1 else BASE/'sdk'/q['job_id']
    old_cache=PRIMARY/'build-cache/native-sdk-20261207-a4';old_runtime=BASE/'runtime/native-sdk-20261207-a4'
    output=BASE/'readbacks'/q['job_id'];runtime=BASE/'runtime'/q['job_id'];cache=PRIMARY/'build-cache'/q['job_id']
    assert all(not p.exists() for p in (output,runtime,cache))
    assert json.loads((old_output/'failure.json').read_bytes())['error']=='build_failed'
    if q['schema_version']==2:assert not sdk.exists()
    sys.dont_write_bytecode=True;sys.path.insert(0,str(old_sdk))
    from Scripts.StructTrain.TimeLearner.native_evidence import load,load_json,require
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,snapshot
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository
    context=ArchiveContext(PRIMARY,'dendr-timelearner2',q['archive_id'],q['storage_id'],'primary');context.checked()
    old_closure=load(old_output/'source-before.json')
    require(source_closure(old_sdk)==old_closure,'source_probe_old_SDK_changed')
    source_before=load(old_output/'source-namespace-before.json')
    def namespace(root):
        rows={}
        for folder,dirs,files in os.walk(root):
            dirs[:]=[n for n in dirs if n!='.git']
            for name in files:
                if name=='.git':continue
                p=Path(folder)/name;require(not p.is_symlink(),'source_probe_source_alias');r=file_record(p)
                rows[p.relative_to(root).as_posix()]=dict(bytes=r['size'],sha256=r['sha256'])
        return rows
    require(namespace(old_sdk)==source_before,'source_probe_old_namespace_changed')
    output.mkdir();registry=Reservations.open_existing(HOST/'resource-reservations.sqlite3')
    volume=Reservations.open_existing(HOST/'resource-reservations-disk2tb.sqlite3')
    lease=disk_lease=thread=None;stop=threading.Event();errors=[]
    def guard():
        context.checked()
        require(shutil.disk_usage(BASE).free>=16*GIB and shutil.disk_usage(PRIMARY).free>=64*GIB,'source_probe_build_disk_floor')
        scopes=[output,runtime]+([sdk] if sdk!=old_sdk else [])
        require(sum(_allocated_output_bytes(p) for p in scopes if p.exists())<=GIB,'source_probe_build_local_ceiling')
        require(not cache.exists() or _allocated_output_bytes(cache)<=2*GIB,'source_probe_build_primary_ceiling')
        if lease:registry.heartbeat(lease['token'],ttl_seconds=3600)
        if disk_lease:volume.heartbeat(disk_lease['token'],ttl_seconds=3600)
    def monitor():
        while not stop.wait(10):
            try:guard()
            except BaseException as error:
                errors.append(str(error));write(output/'resource-limit.json',dict(error=str(error)))
                subprocess.run(['systemctl','--user','kill','--kill-whom=all','--signal=SIGTERM',q['unit']+'.service'],check=True);return
    def command(name,args):
        guard();write(output/(name+'-command.json'),dict(arguments=args))
        with (output/(name+'-stdout.log')).open('xb') as stdout,(output/(name+'-stderr.log')).open('xb') as stderr:
            result=subprocess.run(args,stdout=stdout,stderr=stderr,cwd=cache,timeout=600,
                env=dict(os.environ,GIT_NO_LAZY_FETCH='1',PYTHONDONTWRITEBYTECODE='1'))
        write(output/(name+'-result.json'),dict(returncode=result.returncode))
        require(result.returncode==0 and not errors,'source_probe_'+name+'_failed')
    try:
        require(shutil.disk_usage(BASE).free>=17*GIB and shutil.disk_usage(PRIMARY).free>=66*GIB,'source_probe_build_initial_floor')
        resources=[(controls,'read'),(old_sdk,'read'),(old_output,'read'),(old_runtime,'read'),(output,'write'),(runtime,'write'),
                   (HOST/'framework-initial-threshold-normal-a4','read'),(BASE/'tools/ninja-1.11.1-r1','read')]
        packets=None
        if q['schema_version']==2:
            resources.append((sdk,'write'));packets=Path(q['packet_root'])
            require(packets.parent==PRIMARY/'incoming' and packets.resolve(strict=True)==packets,'source_probe_packet_scope')
        lease=registry.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access=a) for p,a in resources],ttl_seconds=3600,
            demands=dict(slots=1,memory_bytes=4*GIB,disk_bytes=GIB))
        disk_resources=[dict(path=str(old_cache),access='read'),dict(path=str(cache),access='write')]
        if packets is not None:disk_resources.append(dict(path=str(packets),access='read'))
        disk_lease=volume.reserve('dtl2-'+q['job_id'],disk_resources,
            ttl_seconds=3600,demands=dict(disk_bytes=2*GIB))
        write(output/'reservations.json',dict(worker=lease,primary=disk_lease))
        cache.mkdir();runtime.mkdir();thread=threading.Thread(target=monitor,daemon=True);thread.start()
        if packets is not None:
            declaration_path=packets/'source-declaration.json'
            require(file_record(declaration_path)['sha256']==q['source_declaration_sha256'],'source_probe_declaration_changed')
            declaration=load(declaration_path);rows=declaration['repositories']
            require(len(rows)==8 and {r['relative'] for r in rows}==set(old_closure),'source_probe_source_coverage')
            for row in rows:
                relative=row['relative']
                if relative!='root':
                    require(row['projection']['commit']==old_closure[relative]['head'],'source_probe_library_source_changed:'+relative)
                restore_repository(sdk if relative=='root' else sdk/relative,row['projection'],packets)
        new_closure=source_closure(sdk);new_namespace=namespace(sdk)
        write(output/'source-before.json',new_closure);write(output/'source-namespace-before.json',new_namespace)
        recipes=load_json(old_cache/'compile_commands.json');recipe_record=file_record(old_cache/'compile_commands.json')
        require(type(recipes) is list,'source_probe_compile_database_not_array')
        build_record=file_record(old_cache/'build.ninja')
        ninja=BASE/'tools/ninja-1.11.1-r1/ninja';require(file_record(ninja)['sha256']==q['ninja_sha256'],'source_probe_ninja_changed')
        # -t commands only prints the old exact build recipe. No old build runs.
        printed=subprocess.check_output([str(ninja),'-C',str(old_cache),'-t','commands','Test_PulseLib_StorageComponents'],timeout=30,text=True)
        tokens=shlex.split(printed.splitlines()[-1]);start=tokens.index('/usr/bin/c++')
        end=tokens.index('&&',start) if '&&' in tokens[start:] else len(tokens)
        link=tokens[start:end];old_exe=link[link.index('-o')+1]
        require(old_exe==str(old_runtime/'Test_PulseLib_StorageComponents'),'source_probe_link_target_changed')
        libraries=sorted({Path(v) for v in link if v.endswith('.a')})
        require(len(libraries)>=7 and all(p.parent==old_runtime/'Lib.CMake' for p in libraries),'source_probe_closed_library_set')
        library_records={str(p):file_record(p) for p in libraries}
        write(output/'reused-closed-libraries.json',library_records)
        files=['Tests/Integration/Libraries/Test_PulseLib_DendrSource.cpp','Tests/Integration/Libraries/Test_PulseLib_Main.cpp',
               'Tests/Integration/Support/ConsoleLikeInit.cpp','Libraries/Libraries.cpp'];objects=[]
        for index,name in enumerate(files):
            matches=[r for r in recipes if r['file']==str(old_sdk/name) and 'Test_PulseLib_StorageComponents.dir/' in r['command']]
            require(len(matches)==1,'source_probe_compile_recipe_ambiguous:'+name)
            args=shlex.split(matches[0]['command']);obj=cache/(str(index)+'.o');args[args.index('-o')+1]=str(obj)
            args=[v.replace(str(old_sdk),str(sdk)) for v in args]
            if index==0:args[1:1]=['-include','QJsonObject']
            command('compile-'+str(index),args);objects.append(str(obj))
        # Replace the complete old fixture's objects, retaining its exact SDK
        # library order and loader dependencies. Only this one test is linked.
        link=[v for v in link if not v.endswith('.o')];link[link.index('-o')+1]=str(runtime/'Test_PulseLib_DendrSource')
        link[1:1]=objects;command('link',link)
        ini=old_runtime/'NeuroModelerConsole.ini';before_ini=file_record(ini)
        ini_bytes=ini.read_bytes().replace(str(old_sdk).encode(),str(sdk).encode())
        with (runtime/'NeuroModelerConsole.ini').open('xb') as stream:stream.write(ini_bytes)
        require((runtime/'NeuroModelerConsole.ini').read_bytes()==ini_bytes,'source_probe_ini_copy')
        require(source_closure(old_sdk)==old_closure and namespace(old_sdk)==source_before,'source_probe_old_source_changed')
        require(source_closure(sdk)==new_closure and namespace(sdk)==new_namespace,'source_probe_source_changed')
        require({str(p):file_record(p) for p in libraries}==library_records and file_record(ini)==before_ini and
                file_record(old_cache/'compile_commands.json')==recipe_record and file_record(old_cache/'build.ninja')==build_record,
                'source_probe_readonly_inputs_changed')
        # Keep every original semantic feature flag and compiler identity. Only
        # this new runtime location and explicit fixture header flag differ.
        text=(old_cache/'CMakeCache.txt').read_text()
        text=text.replace('NMSDK_DEPLOY_ROOT:PATH='+str(old_runtime),'NMSDK_DEPLOY_ROOT:PATH='+str(runtime))
        text=text.replace(str(old_sdk),str(sdk)).replace(str(old_cache),str(cache))
        (cache/'CMakeCache.txt').write_text(text)
        write(output/'runtime.json',snapshot(sdk,runtime/'Test_PulseLib_DendrSource',runtime/'NeuroModelerConsole.ini',cache/'CMakeCache.txt'))
        write(output/'terminal.json',dict(kind='dendr_timelearner2_source_probe_build_result',execution='completed',validity='valid',
            reused_closed_libraries_exact=True,old_source_cache_and_runtime_unchanged=True,fixture_forced_include='QJsonObject',
            source_translation_units=files,source_root_commit=source_closure(sdk)['root']['head'],native_tests_executed=False,
            scientific_trains=0,scientific_verdict=None))
    except BaseException as error:
        write(output/'failure.json',dict(error=str(error),traceback=traceback.format_exc(),scientific_verdict=None));raise
    finally:
        stop.set()
        if thread:thread.join(timeout=30)
        members=Path('/sys/fs/cgroup')/group.lstrip('/')/'cgroup.procs'
        if set(map(int,members.read_text().split()))=={os.getpid()}:
            if disk_lease:volume.release(disk_lease['token'],note='Source-only fixture compiler/linker children closed')
            if lease:registry.release(lease['token'],note='Source-only fixture compiler/linker children closed')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('controls',type=Path)
    run(parser.parse_args().controls)
