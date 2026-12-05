"""Fresh 1+10 M4 control with refreshed Git identities and retained compiled SDK."""
import argparse
from contextlib import redirect_stdout
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
from types import SimpleNamespace
import traceback

COMPILED='3b311fbefe3e79be936a25271cb6a2340bc5e0f7'
CTL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'


def read(path):return json.loads(Path(path).read_bytes())


def need(value,reason):
    if not value:raise RuntimeError('refreshed_control_'+reason)


def natural(job):
    need(job.get('execution')=='completed' and job.get('validity')=='valid' and
         job.get('returncode')==0 and job.get('all_processes_closed') is True and
         job.get('descendants_terminated') is False,'natural_owned_job_required')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();sys.dont_write_bytecode=True
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    need(re.fullmatch('[0-9a-f]{40}',a.root_commit) and a.root_commit!=COMPILED,'fresh_source_revision')
    source=Path(r'C:\Projects\nmsdk-axone-sdks')/a.root_commit[:8]
    os.environ['PATH']=str(Path(GIT).parent)+os.pathsep+os.environ.get('PATH','')
    def git(repo,*args):return subprocess.check_output([GIT,'-C',str(repo),*args],creationflags=0x08000000).decode().strip()
    need(git(source,'rev-parse','HEAD')==a.root_commit and not git(source,'status','--porcelain','--untracked-files=all'),
         'exact_clean_source')
    need(subprocess.check_output([GIT,'-C',str(source),'show',a.root_commit+':'+SCRIPTS+Path(__file__).name],
         creationflags=0x08000000)==Path(__file__).read_bytes().replace(b'\r\n',b'\n'),'published_controller')
    out=a.output.resolve();need(out.is_relative_to(CTL) and not out.exists(),'fresh_output');out.mkdir(parents=True)
    state=dict(kind='axone_refreshed_m4_control_controller',schema_version=1,root_commit=a.root_commit,
               compiled_root_commit=COMPILED,finished=False,complete=False,build_repeated=False,
               accepted_25_cpp_admission_repeated=False,main_p6_executed=False)
    def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    save()
    try:
        sys.path[:0]=[str(source),str(source/SCRIPTS)]
        from refresh_native_group_control_source import compiled_equivalence,PROTOCOL
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
        from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory
        from Scripts.StructTrain.AxoneTimeLearner import main_group_admission as group
        original=Path(r'C:\Projects\nmsdk-axone-sdks')/COMPILED[:8]
        closure=source_closure(source);original_closure=source_closure(original)
        changed=git(source,'diff','--name-only',COMPILED,a.root_commit).splitlines()
        libraries=('Libraries/Nmsdk-PulseLib','Rdk')
        state['compiled_origin_equivalence']=compiled_equivalence(changed,
            {n:git(source/n,'rev-parse','HEAD^{tree}')for n in libraries},
            {n:git(original/n,'rev-parse','HEAD^{tree}')for n in libraries})
        state['source_closure']=closure;state['compiled_origin_source_closure']=original_closure
        recipe=read(source/PROTOCOL)
        import hashlib
        for row in recipe['source_records']:
            raw=(source/row['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
            need(len(raw)==row['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest()==row['canonical_lf_sha256'],
                 'all_source_records_current:'+row['workspace_path'])
        spec=importlib.util.spec_from_file_location('retained_admission_guard',source/SCRIPTS/'Run-Server15P6PostAdmissionControl.py')
        guard=importlib.util.module_from_spec(spec);spec.loader.exec_module(guard)
        need(guard.admission_ready(CTL/'compiled-p6-admission-201-01/controller/result.json',
            CTL/'compiled-p6-201-source-01/admission-owned-worker.json','5cfac91cb95c9b1d8502a0c3646aae511980da5f'),
            'accepted_closed_25_cpp_required')
        runtime=DATA/'Runtime/3b311fbe-control-projection-01'
        before=inventory(DATA/'Runtime/3b311fbe-release-01')
        need(inventory(runtime)=={k:v for k,v in before.items()if not(k.startswith('Lib.CMake/')and k.lower().endswith('.lib'))},
             'exact_compiled_runtime_projection')
        adapter_path=source/SCRIPTS/'Seal-Server15Attempt.py'
        spec=importlib.util.spec_from_file_location('refreshed_control_archive',adapter_path)
        seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
        short=a.root_commit[:8];execution=DATA/'Experiments'/('native-group-control-'+short+'-execution-01')
        analysis=DATA/'Experiments'/('native-group-control-'+short+'-analysis-01')
        need(not execution.exists() and not analysis.exists(),'no_replay')
        state['phase']='serial_plus_ten_controls';save()
        args=['--source-root',str(source),'--runtime',str(runtime),'--cache',
            r'C:\Projects\nmsdk-axone-builds\3b311fbe-release-01\CMakeCache.txt','--data-root',str(DATA),
            '--output',str(execution),'--root-commit',a.root_commit,'--plan-workspace-path',
            'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P5/native-group-ten-control-v1/plan.json']
        with OwnedWorker(python=sys.executable,entry=source/SCRIPTS/'Run-Server15NativeGroupControl.py',arguments=args,
            output=DATA/'Reviews'/('p6-refreshed-'+short+'-native-01'),memory_bytes=14*1024**3,
            maximum_processes=64,maximum_wall_seconds=86400)as worker:job=worker.wait()
        state['control_owned_job']=job;save();natural(job)
        verdict=read(execution/'result.json')
        need(verdict.get('analysis_complete')is True and verdict.get('cases_complete')==11,'actual_eleven_controls')
        def sealed(folder,maximum):
            with redirect_stdout(io.StringIO()):
                seal.seal(SimpleNamespace(data_root=DATA,archive_id=group.ARCHIVE,attempt=folder,role='analysis',
                    seal_id=folder.name,maximum_bytes=maximum,maximum_files=100000))
            return DATA/'Seals'/folder.name/'pointer.archive.json'
        pointer=sealed(execution,16*1024**3)
        state['phase']='independent_full_trace_parity';save()
        args=['--data-root',str(DATA),'--execution-pointer',str(pointer),'--archive-adapter',str(adapter_path),
              '--archive-adapter-sha256',group.sha(adapter_path),'--output',str(analysis)]
        with OwnedWorker(python=sys.executable,entry=source/SCRIPTS/'Analyze-Server15NativeGroupControl.py',arguments=args,
            output=DATA/'Reviews'/('p6-refreshed-'+short+'-reader-01'),memory_bytes=4*1024**3,
            maximum_processes=16,maximum_wall_seconds=15000)as worker:job=worker.wait()
        state['reader_owned_job']=job;save();natural(job)
        pointer=sealed(analysis,256*1024**2)
        state['control_admission']=group.verify_control(DATA,source,a.root_commit,seal,pointer)
        need(source_closure(source)==closure and source_closure(original)==original_closure,'source_unchanged')
        state.update(complete=True,phase='real_ten_worker_control_verified_binding_pending',control_pointer=str(pointer))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save();return 0 if state['complete']else 1


if __name__=='__main__':raise SystemExit(main())
