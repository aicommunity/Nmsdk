"""Install one private offline plotting environment on M40 or Worker4; zero models."""
import hashlib,json,os,subprocess,sys,venv,time,uuid,shutil
from pathlib import Path


def run(controls):
    controls=Path(controls);q=json.loads((controls/'request.json').read_bytes())
    worker4=q.get('worker_host')=='Worker4'
    base=Path('/home/user/dendr-timelearner2') if worker4 else Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work')
    host=Path('/home/user/Nmsdk-experiments') if worker4 else Path('/media/user/Data/TimeLearnerRefactor')
    assert sys.platform=='linux' and controls.parent==base/'controls' and controls.name==q['job_id']
    assert (q['kind']=='dendr_timelearner2_Worker4_plot_environment' and q['schema_version']==2 and worker4 or
        q['kind']=='dendr_timelearner2_M40_plot_environment' and q['schema_version']==1 and not worker4)
    if worker4:assert sys.version_info[:2]==(3,10)
    assert Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].endswith('/'+q['unit']+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']
    sys.dont_write_bytecode=True;sdk=base/'sdk/historical-python-support-20261207-a1';sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.external_archive import resolve,materialize,store
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.native_evidence import load,require
    ctx=ArchiveContext(Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data'),'dendr-timelearner2',q['archive_id'],q['storage_id'],'primary');root=ctx.checked()
    output=base/'readbacks'/q['job_id'];require(not output.exists(),'plot_environment_new_attempt_required');output.mkdir()
    target=base/'python-environments/gallery-20261210-a1';require(not target.exists(),'plot_environment_already_exists')
    main=Reservations.open_existing(host/'resource-reservations.sqlite3');volume=Reservations.open_existing(host/'resource-reservations-disk2tb.sqlite3');lease=disk=None;before=source_closure(sdk)
    try:
        published=root/'runs'/q['job_id'];deadline=time.monotonic()+(600 if worker4 else 0)
        while True:
            if worker4:
                m=Reservations.read_snapshot(host/'resource-reservations.sqlite3')['available']
                v=Reservations.read_snapshot(host/'resource-reservations-disk2tb.sqlite3')['available']
                if m['slots']<1 or m['memory_bytes']<8*1024**3 or m['disk_bytes']<2*1024**3 or v['disk_bytes']<64*1024**2:
                    require(time.monotonic()<deadline,'plot_environment_resource_wait_exhausted');time.sleep(5);continue
                require(shutil.disk_usage(base).free>=18*1024**3 and shutil.disk_usage(root).free>=64*1024**3+64*1024**2,
                    'plot_environment_disk_floor')
            attempt='dtl2-'+q['job_id']+('-'+uuid.uuid4().hex[:12] if worker4 else '')
            try:
                lease=main.reserve(attempt,[dict(path=str(output),access='write'),dict(path=str(target),access='write')],ttl_seconds=3600,
                    demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=2*1024**3))
                disk=volume.reserve(attempt,[dict(path=str(p),access='write') for p in (root/'objects',published)],ttl_seconds=3600,demands=dict(disk_bytes=64*1024**2))
                break
            except ReservationError as e:
                if lease:main.release(lease['token'],note='Plot preparation resource race; no installation');lease=None
                if not worker4 or str(e) not in ('reservation_capacity_exhausted','reservation_resource_conflict'):raise
                require(time.monotonic()<deadline,'plot_environment_resource_wait_exhausted');time.sleep(5)
        manifest=load(resolve(q['wheels_manifest'],ctx));wheels=output/'wheels';wheels.mkdir()
        require(set(manifest['files'])==set(q['wheel_references']),'plot_environment_wheel_inventory')
        require(sum(r['bytes'] for r in q['wheel_references'].values())<256*1024**2,'plot_environment_wheel_ceiling')
        for name,ref in q['wheel_references'].items():
            require(Path(name).name==name and name.endswith('.whl'),'plot_environment_wheel_name')
            require(manifest['files'][name]==dict(bytes=ref['bytes'],sha256=ref['sha256']),'plot_environment_wheel_manifest_join')
            materialize(ref,wheels/name,ctx)
        target.parent.mkdir(exist_ok=True);venv.EnvBuilder(with_pip=False).create(target);python=target/'bin/python'
        env=dict(os.environ);env.pop('PYTHONPATH',None);env.update(PYTHONDONTWRITEBYTECODE='1',PIP_CONFIG_FILE='/dev/null',MPLCONFIGDIR=str(target/'matplotlib-cache'))
        pip=next(wheels.glob('pip-*.whl'));bootstrap='import sys;sys.path.insert(0,'+repr(str(pip))+');from pip._internal.cli.main import main;sys.exit(main())'
        args=[str(python),'-B','-c',bootstrap,'install','--no-index','--no-cache-dir','--no-compile','--find-links',str(wheels),'--report',str(output/'installation.json'),'matplotlib==3.10.9','pip==26.2.1']
        r=subprocess.run(args,capture_output=True,text=True,timeout=2400,env=env);(output/'installation.log').write_text(r.stdout+r.stderr);require(r.returncode==0,'plot_environment_installation_failed')
        r=subprocess.run([str(python),'-B','-m','pip','check'],capture_output=True,text=True,timeout=60,env=env);require(r.returncode==0,'plot_environment_dependency_check_failed')
        program="import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt;import importlib.metadata,json;fig,ax=plt.subplots();ax.plot([0,1],[0,1]);ax.set_title('Проверка отрисовки');fig.savefig("+repr(str(output/'smoke.png'))+");print(json.dumps({d.metadata['Name']:d.version for d in importlib.metadata.distributions()}))"
        r=subprocess.run([str(python),'-B','-c',program],capture_output=True,text=True,timeout=120,env=env);require(r.returncode==0,'plot_environment_render_smoke_failed');versions=json.loads(r.stdout);require(versions['matplotlib']=='3.10.9','plot_environment_version_changed')
        require(source_closure(sdk)==before,'plot_environment_SDK_changed')
        result=dict(kind='dendr_timelearner2_private_plot_environment',execution='completed',validity='valid',environment=str(target),python=str(python),versions=versions,
            wheel_references=q['wheel_references'],wheel_manifest=q['wheels_manifest'],smoke_png=file_record(output/'smoke.png'),native_model_calls=0,
            source_unchanged=True,source_closure=before,worker_host='Worker4' if worker4 else 'M40',system_packages_modified=False,scientific_gallery_qualified=False)
        (output/'result.json').write_text(json.dumps(result,indent=2)+'\n');ref=store(output/'result.json',ctx);published.mkdir()
        for name,value in [('environment.json',ref),('wheels.json',q['wheels_manifest']),*q['wheel_references'].items()]:write_json_record(published/(name+'.archive.json'),value,output_root=published)
        for name in ['installation.json','installation.log','smoke.png']:write_json_record(published/(name+'.archive.json'),store(output/name,ctx),output_root=published)
        (output/'terminal.json').write_text(json.dumps(dict(execution='completed',validity='valid',reference=ref,native_model_calls=0))+'\n')
    except BaseException as e:
        (output/'failure.json').write_text(json.dumps(dict(error=repr(e),native_model_calls=0,automatic_retry=False))+'\n');raise
    finally:
        if disk:volume.release(disk['token'],note='Private offline environment evidence retained')
        if lease:main.release(lease['token'],note='Plot environment setup closed; no Native calls')

if __name__=='__main__':run(sys.argv[1])
