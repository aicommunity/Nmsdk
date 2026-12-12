import sys,os,json,shutil,hashlib,time,gzip,traceback
from pathlib import Path
control=Path(__file__).resolve().parent;q=json.loads((control/'request.json').read_bytes())
base=Path(q['root']);source=base/'source';build=base/'build';runtime=base/'runtime';out=base/'readback'
for name in q['clear_environment']:os.environ.pop(name,None)
os.environ['MSBUILDDISABLENODEREUSE']='1'
os.environ['VSCMD_SKIP_SENDTELEMETRY']='1'
private_bins=[str(Path(q['prefixes'][i])/'bin') for i in (2,0,3,1)]
os.environ['PATH']=';'.join(private_bins+[os.environ['PATH']])
os.environ['QT_PLUGIN_PATH']=str(Path(q['prefixes'][0])/'plugins')
os.environ['QT_QPA_PLATFORM']='offscreen'
sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute
import Scripts.StructTrain.TimeLearner.windows_process as backend_module
import ctypes as C
sectors=C.c_ulong();bytes_per_sector=C.c_ulong();free_clusters=C.c_ulong();total_clusters=C.c_ulong()
C.windll.kernel32.GetDiskFreeSpaceW.argtypes=[C.c_wchar_p]+[C.POINTER(C.c_ulong)]*4
assert C.windll.kernel32.GetDiskFreeSpaceW(str(base.anchor),C.byref(sectors),C.byref(bytes_per_sector),C.byref(free_clusters),C.byref(total_clusters))
cluster=sectors.value*bytes_per_sector.value
assert cluster>0
# Conservative bound for this fresh tree: each file's logical extent rounded to
# a physical cluster, plus a cluster per entry for directory/metadata overhead.
def allocated(root):
    total=0
    for parent,dirs,files in os.walk(root):
        total+=cluster*(len(dirs)+len(files))
        for name in files:
            path=Path(parent)/name
            try:size=path.stat().st_size
            except FileNotFoundError:continue # compiler may remove a temporary
            total+=((size+cluster-1)//cluster)*cluster
    return total
assert not any(p.exists() for p in (build,runtime,out))
assert file_record(Path(__file__))['sha256']==q['driver_sha256']
assert file_record(control/'stage.py')['sha256']==q['stage_sha256']
for record in q['dependencies']:assert file_record(Path(record['path']))==record
assert shutil.disk_usage(base).free>=q['minimum_free_bytes']+q['maximum_new_bytes']
out.mkdir()
def write(name,value):
    with (out/name).open('x',encoding='utf-8',newline='\n') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')
def inventory(root):
    result={}
    for parent,dirs,files in os.walk(root):
        dirs[:]=[d for d in dirs if d!='.git']
        for n in dirs+files:
            p=Path(parent)/n;assert not p.is_symlink() and not p.is_junction()
        for n in files:
            if n=='.git':continue
            p=Path(parent)/n
            with p.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
            result[p.relative_to(root).as_posix()]=dict(bytes=p.stat().st_size,sha256=sha)
    return result
def compressed(name,value):
    with (out/name).open('xb') as f:
        with gzip.GzipFile(filename='',mode='wb',fileobj=f,mtime=0) as g:g.write(json.dumps(value,sort_keys=True).encode())
last=[0.]
write('disk-budget.json',dict(cluster_bytes=cluster,measurement='conservative_logical_extent_rounded_plus_entry_cluster',maximum_new_bytes=q['maximum_new_bytes']))
def guard(_):
    if time.monotonic()-last[0]<5:return
    last[0]=time.monotonic()
    assert shutil.disk_usage(base).free>=q['minimum_free_bytes'],'windows_sdk_disk_floor'
    assert allocated(base)+allocated(control)<=q['maximum_new_bytes'],'windows_sdk_disk_budget'
accepted=False
try:
    before=source_closure(source);assert before['root']['head']==q['source_commit']
    assert file_record(control/'sources.json')['sha256']==q['sources_sha256']
    expected={}
    for role in json.loads((control/'sources.json').read_bytes()):
        prefix='' if role['relative']=='root' else role['relative']+'/'
        for name,value in role['projection']['inventory'].items():
            if not any(name.startswith(p) if p.endswith('/') else name==p for p in role['projection']['prefixes']):continue
            expected[prefix+name]=dict(bytes=value['bytes'],sha256=value['sha256'])
    namespace=inventory(source);assert namespace==expected,'windows_source_projection_changed'
    compressed('source-before.json.gz',namespace);write('source-closure-before.json',before)
    receipt_path=Path(q['boost_root'])/'copy-receipt.json'
    assert file_record(receipt_path)['sha256']==q['boost_copy_receipt_sha256'],'boost_copy_receipt_changed'
    receipt=json.loads(receipt_path.read_bytes());expected_boost={r['target']:dict(bytes=r['bytes'],sha256=r['sha256']) for r in receipt['files']}
    expected_boost['copy-receipt.json']=dict(bytes=receipt_path.stat().st_size,sha256=q['boost_copy_receipt_sha256'])
    assert inventory(Path(q['boost_root']))==expected_boost,'boost_copy_bytes_changed'
    dependencies={}
    for path in q['prefixes']:
        print('hash dependencies',path,flush=True);dependencies[path]=inventory(Path(path))
    compressed('dependencies-before.json.gz',dependencies)
    for record in q['tools'].values():assert file_record(Path(record['path']))==record
    args=[q['tools']['cmake']['path'],'-S',str(source),'-B',str(build),'-G','Visual Studio 17 2022','-A','x64',
        '-DCMAKE_PROJECT_INCLUDE_BEFORE='+q['tools']['boost_profile']['path'],
        '-DCMAKE_BUILD_TYPE=Release','-DVCPKG_MANIFEST_INSTALL=OFF','-DGFLAGS_USE_TARGET_NAMESPACE=ON',
        '-DBOOST_ROOT='+q['boost_root'],'-DBOOST_PATH='+q['boost_root'],
        '-DBoost_NO_BOOST_CMAKE=ON','-DBoost_COMPILER=-vc142',
        '-DBoost_INCLUDE_DIR='+q['boost_root']+'/include','-DBoost_LIBRARY_DIR_RELEASE='+q['boost_root']+'/lib',
        '-DBoost_LIBRARY_DIR_DEBUG='+q['boost_root']+'/debug/lib',
        '-DBoost_USE_STATIC_LIBS=OFF','-DBoost_USE_STATIC_RUNTIME=OFF',
        '-DCMAKE_PREFIX_PATH='+';'.join(q['prefixes']),'-DCMAKE_TOOLCHAIN_FILE=',
        '-DNMSDK_FORCE_QT_FROM_VCPKG=OFF','-DBUILD_TESTING=ON','-DQT_MAJOR=5',
        '-DGTest_DIR=E:/vcpkg/installed/x64-windows/share/gtest',
        '-Dgflags_DIR='+q['prefixes'][2]+'/lib/cmake/gflags','-Dglog_DIR='+q['prefixes'][2]+'/lib/cmake/glog',
        '-DZLIB_ROOT=E:/vcpkg/installed/x64-windows','-DNMSDK_BUILD_PARALLEL_JOBS=1','-DCMAKE_AUTOGEN_PARALLEL=1',
        '-DNMSDK_DEPLOY_ROOT='+str(runtime),'-DNMSDK_RESOURCE_ROOT='+str(source/'Bin'),
        '-DNO_MOTION_CONTROL=ON','-DRDK_UNICODE_RUN=OFF','-DRDK_LLM_BUILD_EMBEDDED=OFF',
        '-DFETCHCONTENT_FULLY_DISCONNECTED=ON','-DFETCHCONTENT_UPDATES_DISCONNECTED=ON']
    args+=['-DRDK_USE_'+n+'=OFF' for n in q['features_off']]
    guard(None)
    commands=[args,[q['tools']['cmake']['path'],'--build',str(build),'--config','Release','--target',
        'NeuroModelerConsole','Test_PulseLib_StorageComponents','--parallel','1']]
    write('commands.json',commands)
    backend=file_record(Path(backend_module.__file__))
    for stage,command in zip(('configure','build'),commands):
        manifest=dict(schema_version=2,windows_source_root=str(source),source_closure=before,
            executable=q['tools']['cmake'],app_ini=file_record(control/'request.json'),compiler=q['tools']['compiler'],
            resolved_libraries=[],loaded_process_files=None,windows_backend=backend,
            build_flags=dict(role='isolated_recording_windows_sdk_'+stage,parallelism=1,ASan=False,windows_backend_sha256=backend['sha256']),
            loader_environment={k:os.environ.get(k) for k in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')})
        manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
        write(stage+'-runtime.json',manifest);print('starting',stage,flush=True)
        write(stage+'-tool-command.json',dict(arguments=command))
        manifest['executable']=q['tools']['python']
        manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
        write(stage+'-wrapper-runtime.json',manifest)
        stage_args=['-B',str(control/'stage.py'),str(source),str(out/stage/'owned-process.json'),*command]
        result=execute(manifest,stage_args,base,out/stage,memory_bytes=q['memory_bytes'],maximum_processes=32,
            maximum_wall_seconds=q['maximum_wall_seconds'],lock_file=base/'locks/build.lock',monitor=guard)
        write(stage+'-result.json',result)
        assert result['execution']=='completed' and result['validity']=='valid' and result['all_processes_closed'],stage+'_failed'
        if stage=='configure':
            import xml.etree.ElementTree as ET
            projects=list(build.rglob('NeuroModelerConsole.vcxproj'));assert len(projects)==1
            link_dependencies=[n.text or '' for n in ET.parse(projects[0]).iter() if n.tag.endswith('}AdditionalDependencies')]
            assert link_dependencies,'console_link_dependencies_missing'
            for value in link_dependencies:
                assert 'gflags.lib' not in [part.strip().lower() for part in value.split(';')],'unresolved_bare_gflags_library'
            expected=Path(q['prefixes'][2]).resolve()
            assert any('gflags' in part.lower() and Path(part).is_absolute() and Path(part).resolve().is_relative_to(expected)
                for value in link_dependencies for part in value.split(';')),'private_gflags_link_path_missing'
            write('console-link-profile.json',dict(project=str(projects[0]),private_gflags_resolved=True))
            actual_flags=next(line.split('=',1)[1] for line in (build/'CMakeCache.txt').read_text().splitlines() if line.startswith('CMAKE_CXX_FLAGS:STRING='))
            assert '/EHsc' in actual_flags.split(),'windows_cpp_exception_semantics_missing'
            write('compiler-semantics.json',dict(cmake_cxx_flags=actual_flags,standard_flags_preserved=True,boost_profile=q['tools']['boost_profile']))
    assert source_closure(source)==before and inventory(source)==namespace,'frozen_windows_source_changed'
    for path,value in dependencies.items():assert inventory(Path(path))==value,'windows_dependencies_changed'
    for record in q['tools'].values():assert file_record(Path(record['path']))==record
    compressed('runtime-files.json.gz',inventory(runtime))
    assert all(any(runtime.rglob(n)) for n in ('NeuroModelerConsole.exe','Test_PulseLib_StorageComponents.exe'))
    accepted=True
except BaseException as e:
    write('failure.json',dict(reason=str(e),traceback=traceback.format_exc()));raise
finally:
    write('terminal.json',dict(kind='nmsdk_recording_windows_sdk_build',execution='completed' if accepted else 'failed',
        full_sdk_built=accepted,native_tests_executed=False,full_R1_R4_acceptance=False,scientific_verdict=None))
