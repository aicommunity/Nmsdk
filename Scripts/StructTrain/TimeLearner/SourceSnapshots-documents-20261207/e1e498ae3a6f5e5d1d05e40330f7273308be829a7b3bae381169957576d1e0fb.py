"""Deploy exact built native bytes and Git source projections on a Linux worker.

No compiler or neural calculation is started. Actual native tests and effective
model preflights remain separate admission steps after this preparation.
"""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import threading
import traceback


def load(path):
    return json.loads(Path(path).read_bytes())


def write(path, value):
    with Path(path).open('x',encoding='utf8',newline='\n') as stream:
        json.dump(value,stream,indent=2,allow_nan=False)
        stream.write('\n')


def run(controls):
    sys.dont_write_bytecode=True
    os.environ['PYTHONDONTWRITEBYTECODE']='1'
    os.environ['GIT_NO_LAZY_FETCH']='1'
    controls=Path(controls).resolve(strict=True);q=load(controls/'request.json')
    base=Path(q['execution_root']);out=Path(q['output']);data=Path(q['data_root'])
    version=q.get('schema_version')
    assert type(version) is int and version in (1,2)
    assert sys.platform=='linux' and base in (Path('/media/user/Data/TimeLearnerRefactor'),Path('/home/user/Nmsdk-experiments'))
    assert version==2 or base==Path('/media/user/Data/TimeLearnerRefactor')
    assert controls.parent==base/'requests' and out.parent==base/'readbacks' and not out.exists()
    assert q['kind']=='timelearner_linux_native_runtime_deploy'
    assert data==Path('/mnt/disk2tb/Nmsdk-StructTrainExpData') and data.resolve(strict=True)==data
    assert load(data/'data.root.json')['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3'
    packets=Path(q['packet_root']);assert packets.parent==data/'cache/timelearner'
    actor=Path(q['actor']);sys.path.insert(0,str(actor))
    from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository,selected
    from Scripts.StructTrain.TimeLearner.native_runtime_archive import deploy_variant
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
    from Scripts.StructTrain.TimeLearner.external_archive import resolve
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    assert file_record(Path(__file__))['sha256']==q['worker_sha256']
    assert load(Path(q['actor_bootstrap_output'])/'terminal.json')['validity']=='valid'
    before=_source_snapshot(actor,q['actor_commit'])
    declaration=load(controls/'source-declaration.json')
    assert file_record(controls/'source-declaration.json')['sha256']==q['source_declaration_sha256']
    sources={k:Path(v)for k,v in q['sources'].items()};runtimes={k:Path(v)for k,v in q['runtimes'].items()}
    assert set(sources)==set(runtimes)=={'baseline','candidate'}
    assert all(p.parent==base and not p.exists()for p in[*sources.values(),*runtimes.values()])
    nas=Path(q['archive_root'])
    assert nas in (Path('/media/user/Data/Nmsdk-StructTrainExpArchive'),Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive'))
    assert load(nas/'archive.root.json')['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive'
    archive_path=nas/q['runtime_catalog'];archive=load(archive_path)
    assert archive['kind']=='timelearner_built_native_runtime_archive'
    assert shutil.disk_usage(base).free>=q['minimum_free_bytes']+q['maximum_output_bytes']
    out.mkdir();registry=lease=None;stop=threading.Event();thread=None;errors=[]
    scopes=[out,*sources.values(),*runtimes.values()]
    def guard():
        assert not errors
        assert shutil.disk_usage(base).free>=q['minimum_free_bytes'],'runtime_deployment_free_floor'
        assert sum(_allocated_output_bytes(p)for p in scopes if p.exists())<=q['maximum_output_bytes'],'runtime_deployment_output_ceiling'
        if lease is not None:registry.heartbeat(lease['token'],ttl_seconds=900)
    def monitor():
        while not stop.wait(10):
            try:guard()
            except BaseException as error:
                errors.append(str(error));write(out/'resource-limit.json',dict(error=str(error),only_owned_job_stopped=True))
                own=Path('/proc/self/cgroup').read_text().strip().split(':',2)[2];assert own.endswith('/'+q['unit']+'.service')
                subprocess.run(['systemctl','--user','kill','--kill-whom=all','--signal=SIGTERM',q['unit']+'.service'],check=True);return
    def namespace(directory):
        rows={}
        for folder,dirs,files in os.walk(directory):
            dirs[:]=[n for n in dirs if n!='.git']
            for name in files:
                if name=='.git':continue
                p=Path(folder)/name;assert not p.is_symlink();r=file_record(p);rows[p.relative_to(directory).as_posix()]=dict(size=r['size'],sha256=r['sha256'])
        return rows
    try:
        write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
        registry=Reservations.open_existing(Path(q['registry']))
        resources=[dict(path=str(p),access=a)for p,a in[(actor,'read'),(controls,'read'),(out,'write'),(packets,'read'),*[(p,'write')for p in[*sources.values(),*runtimes.values()]]]]
        lease=registry.reserve(q['job_id'],resources,ttl_seconds=900,demands=dict(slots=1,memory_bytes=4*1024**3,disk_bytes=q['maximum_output_bytes']));write(out/'reservation.json',lease)
        thread=threading.Thread(target=monitor,daemon=True);thread.start();summaries={}
        write(out/'runtime-catalog-binding.json',file_record(archive_path))
        for variant,sdk in sources.items():
            expected={};restored=[]
            for row in declaration['variants'][variant]:
                guard();relative=row['relative'];repository=sdk if relative=='root'else sdk/relative
                assert relative=='root'or repository.is_relative_to(sdk)
                restored.append(restore_repository(repository,row['projection'],packets))
                for name,r in row['projection']['inventory'].items():
                    if selected(name,row['projection']['prefixes']):
                        key=name if relative=='root'else relative+'/'+name
                        assert key not in expected;expected[key]=dict(size=r['bytes'],sha256=r['sha256'])
            assert namespace(sdk)==expected
            write(out/(variant+'-source-namespace.json'),expected)
            closure=source_closure(sdk);write(out/(variant+'-source-closure.json'),closure)
            for key in ['NeuroModelerConsole','Test_PulseLib_StorageComponents']:
                assert archive['manifests'][variant+'/'+key]['original']['source_closure']==closure
                resolve(archive['manifests'][variant+'/'+key]['object'],nas)
            guard();deployed=deploy_variant(archive,variant,sdk,runtimes[variant],nas)
            for key,runtime in deployed.items():write(out/(variant+'-'+key+'-runtime.json'),runtime)
            assert namespace(sdk)==expected
            summaries[variant]=dict(repositories=restored,source_files=len(expected),source_closure=closure,runtime_fingerprints={k:r['runtime_fingerprint']for k,r in deployed.items()},original_executable_bytes_preserved=True,native_process_admission_pending=True)
        guard();assert _source_snapshot(actor,q['actor_commit'])==before;write(out/'source-after.json',before)
        write(out/'terminal.json',dict(execution='completed',validity='valid',variants=summaries,original_immutable_builds_unchanged=True,no_recompilation=True,native_integration_on_this_worker_accepted=False,scientific_worker_admitted=False,new_Train=False,scientific_verdict=None))
    except BaseException as error:
        write(out/'failure.json',dict(error=str(error),traceback=traceback.format_exc(),monitor_errors=errors,scientific_verdict=None));raise
    finally:
        stop.set()
        if thread is not None:thread.join(timeout=15)
        if lease is not None:registry.release(lease['token'],note='Source/runtime copy unit finished; no native process was started')


if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('usage: linux_native_runtime_deploy.py CONTROLS')
    try:
        run(sys.argv[1])
    except BaseException as error:
        # Preserve an admission error even when it precedes output allocation.
        c=Path(sys.argv[1]).resolve(strict=True);request=load(c/'request.json')
        base=Path(request['execution_root']);output=Path(request['output'])
        if base in (Path('/media/user/Data/TimeLearnerRefactor'),Path('/home/user/Nmsdk-experiments')) and c.parent==base/'requests' and output.parent==base/'readbacks' and output.name==c.name:
            output.mkdir(exist_ok=True)
            if not(output/'failure.json').exists():
                write(output/'failure.json',dict(error=str(error),traceback=traceback.format_exc(),before_native_process=True,scientific_verdict=None))
        raise
