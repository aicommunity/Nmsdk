"""Build a prepared bound SDK; wait for its actual auxiliary Job members."""
import argparse
import ctypes as C
from ctypes import wintypes as W
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import traceback
from types import SimpleNamespace


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    assert os.name=='nt'and socket.gethostname().upper()=='AQUA3060'
    sdk=Path(r'C:\Projects\nmsdk-axone-sdks')/a.root_commit[:8]
    out=a.output.resolve();assert out.is_relative_to(Path(r'C:\Projects\nmsdk-axone-control'))and not out.exists()
    out.mkdir(parents=True)
    sys.path[:0]=[str(sdk),str(sdk/'Scripts/StructTrain/AxoneTimeLearner')]
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_first_execution as first
    from Scripts.StructTrain.AxoneTimeLearner.main_evaluation_input_contract import verify
    from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_matrix as matrix
    import run_main_evaluation_pipeline as pipeline
    os.environ['PATH']=str(Path(pipeline.binder.GIT).parent)+os.pathsep+os.environ.get('PATH','')
    state=dict(kind='axone_bound_main_p6_build_with_auxiliary_drain',schema_version=1,root_commit=a.root_commit,
        finished=False,complete=False,models_executed=False,claims_changed=False,phase='source_and_first_start_preflight')
    def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    save()
    try:
        before=source_closure(sdk)
        assert before['root']['head']==a.root_commit and all(v['status']==''for v in before.values())
        protocol=first.h.read(sdk/pipeline.binder.PROTOCOL)
        state['input_dependencies']=verify(protocol,sdk)
        contexts={selected:pipeline.context(SimpleNamespace(source_root=sdk,root_commit=a.root_commit,
            data_root=Path(r'E:\Nmsdk-AxoneTimeLearner-Data'),condition_id=selected))
            for selected in matrix.declaration()['groups'][0]['condition_ids']}
        proofs=[]
        for selected,c in contexts.items():
            assert first.available(c,a.root_commit)
            _,proof=first.evidence(c,a.root_commit);proofs.append(dict(case_id=selected,proof=proof))
        state['ten_first_execution_proofs']=proofs;state['phase']='full_sdk_build';save()
        args=['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(sdk/
            'Scripts/StructTrain/AxoneTimeLearner/Build-Server15BoundMainP6.ps1'),'-RootCommit',a.root_commit,'-Jobs','6']
        with(out/'build.stdout.log').open('xb')as stdout,(out/'build.stderr.log').open('xb')as stderr:
            result=subprocess.run(args,stdout=stdout,stderr=stderr,creationflags=0x08000000)
        state['build_profile_returncode']=result.returncode;save();assert result.returncode==0
        state['phase']='waiting_for_actual_owned_auxiliaries';save()
        request=json.loads((Path.cwd()/'request.json').read_bytes());api=_Windows()
        kernel=C.WinDLL('kernel32',use_last_error=True)
        open_job=kernel.OpenJobObjectW;open_job.argtypes=[W.DWORD,W.BOOL,W.LPCWSTR];open_job.restype=W.HANDLE
        open_process=kernel.OpenProcess;open_process.argtypes=[W.DWORD,W.BOOL,W.DWORD];open_process.restype=W.HANDLE
        job=open_job(4,False,request['job_name']);assert job
        observed={};started=time.monotonic()
        try:
            while True:
                pids=api.pids(job);assert os.getpid()in pids
                others=sorted(set(pids)-{os.getpid()})
                state.update(auxiliary_pids_current=others,auxiliary_wait_seconds=time.monotonic()-started)
                for pid in others:
                    handle=open_process(0x1000|0x100000,False,pid)
                    if handle:
                        try:
                            identity=api.identity(handle);observed[str(pid)+':'+identity['creation_filetime']]=dict(pid=pid,**identity)
                        finally:api.close(handle)
                state['observed_actual_auxiliaries']=list(observed.values());save()
                if not others:break
                assert time.monotonic()-started<300,'owned_build_auxiliaries_did_not_close_naturally'
                time.sleep(.25)
        finally:api.close(job)
        assert source_closure(sdk)==before
        state.update(complete=True,phase='compiled_source_unchanged_pending_new_cpp25',
            source_closure=before,all_auxiliaries_closed_before_wrapper_exit=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save();return 0 if state['complete']else 1


if __name__=='__main__':raise SystemExit(main())
