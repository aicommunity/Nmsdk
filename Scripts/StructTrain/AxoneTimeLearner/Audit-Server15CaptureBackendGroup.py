"""Verify ten closed capture controls and independently compare all 90 windows."""
from __future__ import annotations
import argparse
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import sys
import traceback
import uuid

CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\2afbe214')
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def read(path):return json.loads(Path(path).read_bytes())
def need(v,r):
    if not v:raise RuntimeError(r)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--archive-adapter',type=Path,required=True);a=p.parse_args()
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','capture_backend_group_audit_server15')
    sys.dont_write_bytecode=True;sys.path[:0]=[str(SDK),str(SDK/'Scripts/StructTrain/AxoneTimeLearner')]
    git=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd')
    os.environ['PATH']=str(git)+os.pathsep+os.environ.get('PATH','')
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    seal=load('capture_backend_group_audit_seal',a.archive_adapter);seal.root_identity(DATA,ARCHIVE)
    out=a.output.resolve();need(not out.exists() and out.is_relative_to(DATA/'Experiments'),'capture_backend_group_audit_fresh');out.mkdir()
    result=dict(kind='axone_capture_backend_group_analysis',schema_version=1,analysis_complete=False,
        models_executed_by_reader=False,scientific_matrix_execution_authorized=False,rows=[])
    pool=DiskCapacity(CTL/'capture-supervision-primary-capacity-v1')
    def sealed(folder,role,limit):
        pointer=DATA/'Seals'/folder.name/'pointer.archive.json'
        with contextlib.redirect_stdout(io.StringIO()):
            if not pointer.exists():seal.seal(argparse.Namespace(data_root=DATA,archive_id=ARCHIVE,attempt=folder,role=role,seal_id=folder.name,maximum_bytes=limit,maximum_files=30000))
            seal.verify(argparse.Namespace(data_root=DATA,archive_id=ARCHIVE,verify_pointer=pointer,maximum_bytes=limit,maximum_files=30000))
        return pointer,read(pointer)
    try:
        folder=DATA/'Experiments/capture-backend-m4-group-191-01';execution=read(folder/'result.json')
        outer_group=read(CTL/'capture-supervision-191-group-01/worker.json')
        need(execution['complete'] is True and execution['all_owned_worker_jobs_closed'] is True and
            outer_group['all_processes_closed'] is True and outer_group['returncode']==0 and
            not outer_group['descendants_terminated'],'capture_backend_group_actual_outer_closure')
        registry=Path(execution['registry_directory']);gid=execution['group_id'];directory=registry/'groups'/gid
        manifest=read(directory/'manifest.json');state=read(directory/'state.json');run=execution['group_result']
        need(state['state']=='closed' and state['closure']['mode']=='owned_jobs_closed' and len(state['closure']['jobs'])==10 and
            all(v['pids']==[] for v in state['closure']['jobs']) and len(manifest['workers'])==10,'capture_backend_group_kernel_empty')
        limit_helper=load('capture_backend_group_limit_helper',Path(__file__).parent/'Finalize-Server15NodeGroupControls.py')
        expected_backend='4d30731e0f7e4f5f4c51d5c3a0eaa3cf62ae7c7a0a6042725010ff849e5f0c97'
        single=read(DATA/'NativeChecks/capture-backend-m4-single-191-02/runtime.json');intervals=[];jobs=set()
        for i in range(10):
            case=f'p{i:02}';attempt=f'capture-backend-m4-parallel-191-p{i:02}-01';native=DATA/'NativeChecks'/attempt
            pointer,np=sealed(native,'native',256*1024**2)
            need(np['status']['native_checks_passed'] is True,'capture_backend_group_native_failed')
            rt=read(native/'runtime.json');process=read(native/'native-gate/process/result.json');owned=read(native/'native-gate/process/owned-process.json')
            need(rt['windows_backend']['sha256']==expected_backend and rt['source_closure']==single['source_closure'] and
                all(rt[k]['sha256']==single[k]['sha256'] for k in ('executable','app_ini','compiler')) and
                sorted(r['sha256'] for r in rt['resolved_libraries'])==sorted(r['sha256'] for r in single['resolved_libraries']) and
                read(native/'runtime-files-before.json')==read(native/'runtime-files-after.json'),
                'capture_backend_group_compiled_or_supervision_context')
            need(process['execution']=='completed' and process['returncode']==0 and process['all_processes_closed'] is True and
                process['runtime_provenance']=='loaded_files_captured' and process['cooperative_capture']=='completed' and
                not process['descendants_terminated'],'capture_backend_group_natural_native_closure')
            before=read(native/'native-group-admission-before.json');after=read(native/'native-group-admission-after.json')
            binding=read(directory/('registration-'+str(i)+'.json'))['binding'];worker=manifest['workers'][i];outer=run['workers'][case]
            need(before==after and before['case_id']==case and before['group_id']==gid and before['worker_binding']==binding and
                before['caller_pid']==binding['pid'] and before['owner']==manifest['owner'] and
                before['caller_kernel_job_membership_verified'] is True and before['coordinator_lock_observed_held'] is True and
                binding['job_name']==worker['job_name'],'capture_backend_group_actual_live_admission')
            need(limit_helper.applied_limits_unchanged(read(native/'native-gate/process/limits-before-exec.json'),
                read(native/'native-gate/process/limits-after.json'),1024**3) and
                limit_helper.applied_limits_unchanged(read(directory/('w'+str(i))/'limits-before-exec.json'),
                read(directory/('w'+str(i))/'limits-after.json'),1280*1024**2),'capture_backend_group_actual_limits')
            start,end=(int(process['process_times'][k]) for k in ('creation_filetime','exit_filetime'))
            need(owned['creation_filetime']==process['process_times']['creation_filetime'] and outer['all_processes_closed'] is True and
                outer['execution']=='completed' and outer['returncode']==0 and not outer['descendants_terminated'] and
                outer['process_times']['creation_filetime']==binding['creation_filetime'] and outer['job_name']==worker['job_name'] and
                int(outer['process_times']['creation_filetime'])<=start<end<=int(outer['process_times']['exit_filetime']),
                'capture_backend_group_nested_kernel_interval')
            intervals.append((start,end));jobs.add(process['job_name'])
            ticket=read(DATA/'Reservations/MainDisk'/(attempt+'.json'));pool.commit_closed(ticket['token'],np['total_bytes'],np)
            label=attempt+'-analysis-01';analysis=DATA/'Experiments'/label
            reservation=pool.reserve(label,'capture_backend_m4_parallel_'+case+'_reader',execution['producer_root'],32*1024**2,str(uuid.uuid4()),purpose='analysis')
            args=['--data-root',str(DATA),'--archive-id',ARCHIVE,'--gate-pointer',str(pointer),
                '--baseline-pointer',str(DATA/'Seals/local-m4-smoke-076e0260-01/pointer.archive.json'),
                '--archive-adapter',str(a.archive_adapter),'--archive-adapter-sha256',file_record(a.archive_adapter)['sha256'],'--output',str(analysis)]
            with OwnedWorker(python=sys.executable,entry=SDK/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15LocalFeedbackM4Control.py',
                arguments=args,output=DATA/'Reviews'/(label+'-job'),memory_bytes=2*1024**3,maximum_processes=8,maximum_wall_seconds=1200) as worker:job=worker.wait()
            ap,av=sealed(analysis,'analysis',32*1024**2);pool.commit_analysis_closed(read(reservation)['token'],av,job)
            proof=read(analysis/'result.json');need(job['returncode']==0 and job['all_processes_closed'] is True and proof['analysis_complete'] is True and
                proof['windows']==9 and proof['samples_per_window']==30001,'capture_backend_group_full_csv_parity')
            result['rows'].append(dict(attempt_id=attempt,native_pointer=str(pointer),analysis_pointer=str(ap),windows=9,samples_per_window=30001))
        overlap=min(v[1] for v in intervals)-max(v[0] for v in intervals)
        need(len(jobs)==10 and overlap>0,'capture_backend_group_no_common_native_interval')
        gp,_=sealed(folder,'analysis',128*1024**2)
        result.update(analysis_complete=True,group_pointer=str(gp),common_native_overlap_seconds=overlap/10**7,
            parallel_workers=10,windows=90,samples_per_window=30001,all_native_and_outer_jobs_closed=True,
            actual_backend_sha256=expected_backend,compiled_root_commit='2afbe2145151b9f11f9a93649ec1d3a34cb1ae77')
    except Exception:result['error']=traceback.format_exc()
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='rows'}));return 0 if result['analysis_complete'] else 1


if __name__=='__main__':raise SystemExit(main())
