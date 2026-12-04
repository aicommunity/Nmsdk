"""Execute real decoder admission and one/ten-process parity for SDK5c2f63ac.

This published external controller does not change the compiled SDK and
never starts a primary P4 Train. Every worker retains a Windows Job.
"""
import argparse
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
from types import SimpleNamespace
import uuid

COMPILED='5c2f63ac1761a8941a3b2f1797ac07023c8ef240'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
SELF=SCRIPTS+'Run-Server15P4ContinuationControls.py'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--producer-root-commit',required=True)
    a=p.parse_args();source=Path(r'C:\Projects\nmsdk-axone-sdks')/COMPILED[:8]
    sys.path[:0]=[str(source),str(source/SCRIPTS)]
    from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_lineage as h
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity,record
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    from Scripts.StructTrain.AxoneTimeLearner import main_group_admission as group
    h.need(socket.gethostname().upper()=='AQUA3060','server15_required')
    published=subprocess.check_output([GIT,'-C',str(source),'show',a.producer_root_commit+':'+SELF],creationflags=0x08000000)
    h.need(published==Path(__file__).read_bytes(),'unpublished_continuation_control_producer')
    os.environ['PATH']=str(Path(GIT).parent)+os.pathsep+os.environ.get('PATH','')
    short=COMPILED[:8];out=CONTROL/('p4-continuation-controls-'+short+'-01')
    native_id='main-axone-admission-full-'+short+'-01'
    execution_id='native-group-control-'+short+'-execution-01'
    analysis_id='native-group-control-'+short+'-analysis-01'
    native=DATA/'NativeChecks'/native_id;execution=DATA/'Experiments'/execution_id;analysis=DATA/'Experiments'/analysis_id
    for path in (out,native,execution,analysis,DATA/'Seals'/native_id,DATA/'Seals'/execution_id,DATA/'Seals'/analysis_id):
        h.need(not path.exists(),'fresh_continuation_controls_required:'+str(path))
    build=h.read(CONTROL/('p4-continuation-build-'+short+'-01')/'state.json')
    h.need(build['root_commit']==COMPILED and build['finished'] is True and build['complete'] is True and
        build['full_sdk_compiled'] is True,'completed_continuation_sdk_required')
    out.mkdir();state=dict(kind='axone_p4_continuation_controls',schema_version=1,compiled_root_commit=COMPILED,
        producer_root_commit=a.producer_root_commit,producer_sha256=h.sha(published),finished=False,complete=False,
        primary_training_started=False,classification_evaluated=False,actual_nine_cpp_checks_passed=False,
        actual_one_ten_process_parity_passed=False,phase='preflight',workers=[])
    def save():(out/'state.json').write_bytes((json.dumps(state,indent=2,allow_nan=False)+'\n').encode())
    def phase(name):state['phase']=name;save()
    def worker(entry,arguments,name,memory,processes,wall):
        job_dir=DATA/'Reviews'/name
        w=OwnedWorker(python=sys.executable,entry=entry,arguments=[str(v) for v in arguments],output=job_dir,
            memory_bytes=memory,maximum_processes=processes,maximum_wall_seconds=wall)
        result=w.wait();state['workers'].append(dict(result_path=str(job_dir/'result.json'),**record(job_dir/'result.json')));save()
        h.need(result['all_processes_closed'] is True and result['descendants_terminated'] is False,
            'continuation_control_worker_did_not_close_naturally')
        return result
    seal=h.load('continuation_controls_archive',source/SCRIPTS/'Seal-Server15Attempt.py')
    def archive(path,role):
        with redirect_stdout(io.StringIO()):
            seal.seal(SimpleNamespace(data_root=DATA,archive_id=h.ARCHIVE,attempt=path,role=role,seal_id=path.name,
                maximum_bytes=16*1024**3,maximum_files=100000))
            pointer=DATA/'Seals'/path.name/'pointer.archive.json'
            seal.verify(SimpleNamespace(data_root=DATA,archive_id=h.ARCHIVE,verify_pointer=pointer,
                maximum_bytes=16*1024**3,maximum_files=100000))
        return pointer
    save()
    try:
        seal.root_identity(DATA,h.ARCHIVE)
        pool=DiskCapacity(CONTROL/'main-capacity-v1')
        ticket=pool.reserve(native_id,'main_cpp_admission',COMPILED,1280*1024**2,str(uuid.uuid4()))
        state['native_capacity_ticket']=dict(path=str(ticket),**record(ticket));save()
        runtime=DATA/'Runtime'/(short+'-release-01');cache=Path(r'C:\Projects\nmsdk-axone-builds')/(short+'-release-01')/'CMakeCache.txt'
        phase('nine_cpp_declaration_checks')
        job=worker(source/SCRIPTS/'Run-Server15NativeGate.py',[
            '--source-root',source,'--runtime',runtime,'--cache',cache,'--protocol',source/BASE/'protocols/P4-main-axone-admission-v7.json',
            '--data-root',DATA,'--output',native,'--archive-id',h.ARCHIVE,'--expected-root-commit',COMPILED,
            '--partition','all','--wall-seconds','900','--memory-bytes',str(2*1024**3)],
            'p4-continuation-admission-'+short+'-job-01',4*1024**3,8,1200)
        pointer=archive(native,'native');value=h.read(pointer)
        state['native_quantity_commit']=pool.commit_closed(h.read(ticket)['token'],value['total_bytes'],value)
        state['native_admission_pointer']=dict(path=str(pointer),**record(pointer));save()
        h.need(job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and
            value['status']['native_checks_passed'] is True and h.read(native/'result.json')['expected_cases']==9,
            'nine_real_cpp_checks_not_accepted')
        state['actual_nine_cpp_checks_passed']=True;save()
        phase('one_then_ten_real_native_process_controls')
        job=worker(source/SCRIPTS/'Run-Server15NativeGroupControl.py',[
            '--source-root',source,'--runtime',runtime,'--cache',cache,'--data-root',DATA,'--output',execution,
            '--root-commit',COMPILED,'--plan-workspace-path',BASE+'P5/native-group-ten-control-v1/plan.json'],
            'p4-continuation-parity-execution-'+short+'-job-01',20*1024**3,64,14400)
        execution_pointer=archive(execution,'analysis')
        state['control_execution_pointer']=dict(path=str(execution_pointer),**record(execution_pointer));save()
        h.need(job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and
            h.read(execution/'result.json')['native_controls_complete'] is True,'real_process_control_failed_no_retry')
        phase('independent_full_trace_and_process_interval_analysis')
        adapter=source/SCRIPTS/'Seal-Server15Attempt.py'
        job=worker(source/SCRIPTS/'Analyze-Server15NativeGroupControl.py',[
            '--data-root',DATA,'--execution-pointer',execution_pointer,'--archive-adapter',adapter,
            '--archive-adapter-sha256',h.sha(adapter.read_bytes()),'--output',analysis],
            'p4-continuation-parity-analysis-'+short+'-job-01',8*1024**3,8,14400)
        analysis_pointer=archive(analysis,'analysis')
        state['control_analysis_pointer']=dict(path=str(analysis_pointer),**record(analysis_pointer));save()
        h.need(job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0,
            'independent_process_control_analysis_failed')
        state['control_admission']=group.verify_control(DATA,source,COMPILED,seal,analysis_pointer)
        state['actual_one_ten_process_parity_passed']=True;state['complete']=True
        phase('actual_controls_accepted_main_matrix_binding_pending')
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save()
    print(json.dumps({k:state.get(k) for k in ('complete','phase','error')}))
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
