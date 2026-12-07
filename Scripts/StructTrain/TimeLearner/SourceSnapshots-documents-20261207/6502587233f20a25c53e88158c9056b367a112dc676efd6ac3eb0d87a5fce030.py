"""Prepare a fresh, inventoried Python tool directory without global installs."""
from pathlib import Path
import argparse
import json
import os
import shutil
import subprocess
import sys
import threading
import traceback
import _thread


def load(p):return json.loads(Path(p).read_bytes())


def write(p,v):
    with Path(p).open('x',encoding='utf-8',newline='\n')as f:
        json.dump(v,f,indent=2,allow_nan=False);f.write('\n')


def run(controls):
    c=Path(controls).resolve(strict=True);q=load(c/'request.json');base=Path(q['base']);out=Path(q['output'])
    assert q['kind']=='timelearner_worker_python_packages'and q['schema_version']==1
    assert base in [Path('/home/user/Nmsdk-experiments'),Path('/home/user/timelearner-refactor')]
    assert c.parent==base/'requests'and out.parent==base/'readbacks'and not out.exists()
    requirements=q['requirements'];assert type(requirements)is list and 0<len(requirements)<=8
    assert all(type(r)is str and r and len(r)<128 and all(ch.isalnum()or ch in '._-<>=!,'for ch in r)for r in requirements)
    out.mkdir();sys.dont_write_bytecode=True;sys.path.insert(0,q['actor'])
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes,_source_snapshot
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    registry=Reservations.open_existing(base/'resource-reservations.sqlite3');lease=thread=None;stop=threading.Event();errors=[]
    write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    try:
        before=_source_snapshot(q['actor'],q['actor_commit']);write(out/'source-before.json',before)
        assert shutil.disk_usage(base).free>=q['minimum_free_bytes']+q['maximum_output_bytes']
        lease=registry.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(Path(q['actor']),'read'),(c,'read'),(out,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['maximum_output_bytes']));write(out/'reservation.json',lease)
        def monitor():
            while not stop.wait(5):
                try:
                    registry.heartbeat(lease['token'],ttl_seconds=600)
                    assert shutil.disk_usage(base).free>=q['minimum_free_bytes']
                    assert _allocated_output_bytes(out)<=q['maximum_output_bytes']
                    assert not(out/'cancel.request').exists()
                except BaseException as e:errors.append(str(e));_thread.interrupt_main();return
        thread=threading.Thread(target=monitor,daemon=True);thread.start()
        wheels=out/'wheels';libs=out/'libs';wheels.mkdir()
        env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PIP_DISABLE_PIP_VERSION_CHECK='1',PIP_CACHE_DIR=str(out/'pip-cache'),MPLCONFIGDIR=str(out/'mpl-config'))
        for name,args in [('download',['download','--no-cache-dir','--only-binary=:all:','--dest',str(wheels),*requirements]),('install',['install','--no-cache-dir','--no-index','--find-links',str(wheels),'--no-compile','--target',str(libs),*requirements])]:
            with(out/(name+'-stdout.log')).open('xb')as stdout,(out/(name+'-stderr.log')).open('xb')as stderr:
                subprocess.run([sys.executable,'-B','-m','pip',*args],stdout=stdout,stderr=stderr,env=env,check=True)
            assert not errors,str(errors)
        probe="import importlib.metadata,json,sys;sys.path.insert(0,sys.argv[1]);import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt;f,a=plt.subplots();a.plot([0,1],[0,1]);f.canvas.draw();plt.close(f);print(json.dumps({'python':sys.version,'matplotlib':matplotlib.__version__,'backend':matplotlib.get_backend(),'resolved_requirements':sorted(d.metadata['Name']+'=='+d.version for d in importlib.metadata.distributions(path=[sys.argv[1]]))}))"
        result=subprocess.run([sys.executable,'-I','-B','-c',probe,str(libs)],env=env,capture_output=True,check=True)
        runtime=json.loads(result.stdout);runtime['python_executable']=file_record(Path(sys.executable).resolve(strict=True));runtime['wheels']={p.name:file_record(p)for p in wheels.iterdir()};write(out/'runtime.json',runtime)
        (out/'requirements.resolved.txt').write_text('\n'.join(runtime['resolved_requirements'])+'\n')
        assert not errors and _source_snapshot(q['actor'],q['actor_commit'])==before
        write(out/'source-after.json',before)
        write(out/'terminal.json',dict(execution='completed',validity='imports_and_Agg_draw_verified',runtime=file_record(out/'runtime.json'),libs=str(libs),requirements=requirements,global_packages_changed=False,model_executed=False,scientific_verdict=None))
    except BaseException as e:
        write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),monitor_errors=errors,scientific_verdict=None));raise
    finally:
        stop.set()
        if thread is not None:thread.join(timeout=10)
        if lease is not None:registry.release(lease['token'],note='Owned Python tool preparation closed')


def main():
    p=argparse.ArgumentParser();p.add_argument('--controls',required=True);run(p.parse_args().controls)


if __name__=='__main__':main()
