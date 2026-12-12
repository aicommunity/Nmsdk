import os,sys,json,subprocess,shutil,threading,traceback
from pathlib import Path
control=Path(__file__).resolve().parent;q=json.loads((control/'request.json').read_bytes())
actor=Path(q['actor']);sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries
from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository,selected
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
base=actor.parent.parent;out=base/'readbacks'/q['job_id'];assert not out.exists()
for name,digest in q['controls'].items():assert file_record(control/name)['sha256']==digest
assert os.sched_getaffinity(0)=={3} and os.getpriority(os.PRIO_PROCESS,0)==10
assert shutil.disk_usage(base).free>=16*1024**3+2*1024**3
r=Reservations.open_existing(base/'resource-reservations.sqlite3')
lease=r.reserve(q['job_id'],[dict(path=str(p),access=a) for p,a in ((actor,'read'),(control,'read'),(out,'write'))],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=2*1024**3))
stop=threading.Event();errors=[]
def write(name,value):
    with (out/name).open('x') as stream:json.dump(value,stream,indent=2)
def guard():
    while not stop.wait(3):
        try:
            r.heartbeat(lease['token'],ttl_seconds=1200)
            assert _allocated_output_bytes(out)<1792*1024**2
            assert shutil.disk_usage(base).free>=16*1024**3
        except BaseException as error:
            errors.append(str(error))
            import signal
            group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
            for pid in map(int,(group/'cgroup.procs').read_text().split()):
                if pid!=os.getpid():
                    try:os.kill(pid,signal.SIGTERM)
                    except ProcessLookupError:pass
            return
def run(name,args,timeout=600):
    with (out/(name+'-stdout.log')).open('xb') as stdout,(out/(name+'-stderr.log')).open('xb') as stderr:
        child=subprocess.Popen(args,stdout=stdout,stderr=stderr,cwd=out/'packages')
        try:assert child.wait(timeout=timeout)==0,name+' failed'
        finally:
            if child.poll() is None:child.kill();child.wait()
    assert not errors,errors
try:
    out.mkdir();write('reservation.json',lease);thread=threading.Thread(target=guard,daemon=True);thread.start()
    before=_source_snapshot(actor,q['actor_commit'])
    for path,sha in q['tools'].items():assert file_record(Path(path))['sha256']==sha
    metadata=json.loads((control/'packages.json').read_bytes())
    packages=out/'packages';packages.mkdir();sdk=out/'sdk';sdk.mkdir()
    run('download',['/usr/bin/apt-get','download',*[p['package']+'='+p['version'] for p in metadata['packages']]],timeout=600)
    archives=sorted(packages.glob('*.deb'));expected={p['sha256']:p for p in metadata['packages']};seen=set()
    assert len(archives)==len(expected)
    receipts=[]
    for ordinal,path in enumerate(archives):
        record=file_record(path);assert record['sha256'] in expected and record['sha256'] not in seen
        package=expected[record['sha256']];assert record['size']==package['bytes'];seen.add(record['sha256'])
        run('extract-'+str(ordinal),['/usr/bin/dpkg-deb','--extract',str(path),str(sdk)])
        receipts.append(dict(package=package,archive=record))
    assert seen==set(expected)
    for record in metadata['runtime_copies']:
        source=Path(record['source']);actual=file_record(source)
        assert actual['sha256']==record['sha256'] and actual['size']==record['bytes']
        target=sdk/record['target'];assert target.resolve().is_relative_to(sdk.resolve()) and not target.exists()
        target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
        assert file_record(target)['sha256']==record['sha256']
    os.environ['LD_LIBRARY_PATH']=str(sdk/'usr/lib/x86_64-linux-gnu')
    compiler=sdk/'usr/bin/g++-11';assert compiler.exists()
    smoke=out/'toolchain-smoke.cpp'
    smoke.write_text('#include <span>\n#include <bit>\n#include <cstdint>\n#include <iostream>\nint main(){double a[]={-0.,1.};std::span<double> p(a);std::cout<<p.size();return p.size()==2 && std::bit_cast<std::uint64_t>(p[0])==0x8000000000000000ULL?0:1;}\n')
    run('toolchain-smoke-compile',[str(compiler),'-std=c++20',str(smoke),'-o',str(out/'toolchain-smoke')])
    run('toolchain-smoke-run',[str(out/'toolchain-smoke')])
    write('toolchain.json',dict(compiler=file_record(compiler),source=file_record(smoke),binary=file_record(out/'toolchain-smoke'),standard='C++20',scientific_verdict=None))
    inventory={}
    for directory,dirs,files in os.walk(sdk,followlinks=False):
        for name in dirs+files:
            path=Path(directory)/name
            if path.is_symlink():inventory[path.relative_to(sdk).as_posix()]=dict(symlink=os.readlink(path))
            elif path.is_file():inventory[path.relative_to(sdk).as_posix()]=file_record(path)
    write('packages-verified.json',receipts);write('sdk-files.json',inventory)
    configs={}
    for name in ('Qt5CoreConfig.cmake','gflags-config.cmake','glog-config.cmake'):
        paths=list(sdk.rglob(name));assert len(paths)==1,(name,len(paths));configs[name]=file_record(paths[0])
    write('sdk-configs.json',configs)
    assert _source_snapshot(actor,q['actor_commit'])==before
    for name,digest in q['controls'].items():assert file_record(control/name)['sha256']==digest
    write('terminal.json',dict(execution='completed',packages=len(receipts),private_sdk=str(sdk),global_packages_installed=False,scientific_verdict=None,full_R1_R4_acceptance=False))
except BaseException as error:
    if out.exists():write('failure.json',dict(reason=str(error),traceback=traceback.format_exc()))
    raise
finally:
    stop.set()
    if 'thread' in globals():thread.join(timeout=10)
    group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
    if set(map(int,(group/'cgroup.procs').read_text().split()))=={os.getpid()}:r.release(lease['token'],note='Private apt package download/extraction group closed; no system installation')
