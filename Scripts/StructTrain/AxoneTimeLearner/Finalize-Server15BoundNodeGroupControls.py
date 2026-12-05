"""Read closed peer groups and all ninety windows on .15; never run a model."""
from __future__ import annotations
import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path,PureWindowsPath
import socket
import subprocess
import sys
import traceback
import uuid

GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\0af2f8e0')
ROOT='0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e'
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'


def need(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(Path(path).read_bytes())
def record(path):
    raw=Path(path).read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
def files(root):return {p.relative_to(root).as_posix():record(p)for p in sorted(root.rglob('*'))if p.is_file()}


def applied_limits_unchanged(before,after,memory_bytes):
    keys={'flags','memory_bytes','maximum_processes','peak_job_memory_bytes'}
    if type(before)is not dict or type(after)is not dict or set(before)!=keys or set(after)!=keys:return False
    if not all(type(v)is int for value in (before,after)for v in value.values()):return False
    expected=dict(flags=8712,memory_bytes=memory_bytes,maximum_processes=8)
    return (all(value[key]==requested for value in (before,after)for key,requested in expected.items()) and
        0<=before['peak_job_memory_bytes']<=after['peak_job_memory_bytes']<=memory_bytes)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--node',choices=('n08','n14'),required=True)
    for name in ('data-root','output','archive-adapter'):p.add_argument('--'+name,required=True,type=Path)
    p.add_argument('--producer-root',required=True);p.add_argument('--reader-number',type=int,default=1);a=p.parse_args()
    sys.dont_write_bytecode=True
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060' and 1<=a.reader_number<=99,'node_group_reader_server15')
    os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','')
    os.environ.update(GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never')
    sys.path[:0]=[str(SDK),str(SDK/'Scripts/StructTrain/AxoneTimeLearner')]
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    seal=load(a.archive_adapter,'node_group_finalizer_seal');data,marker,_=seal.root_identity(a.data_root,ARCHIVE)
    output=a.output.resolve();need(not output.exists() and output.is_relative_to(data/'Experiments'),'node_group_fresh_analysis_output');output.mkdir()
    report=dict(kind='axone_windows_node_group_control_analysis',schema_version=1,analysis_complete=False,models_executed_by_reader=False,
        scientific_matrix_executed=False,classification_evaluated=False,execution_node=a.node,producer_sha256=record(Path(__file__))['sha256'])
    pool=DiskCapacity(r'C:\Projects\nmsdk-axone-control\bound-runtime-control-primary-capacity-v1')
    def verified(pointer,role):
        with contextlib.redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=data,archive_id=ARCHIVE,
            verify_pointer=pointer,maximum_bytes=4*1024**3,maximum_files=30000))
        value=read(pointer);need(value['status']['role']==role,'node_group_pointer_role');return value,data/value['attempt_relative']
    def sealed(folder,role):
        pointer=data/'Seals'/folder.name/'pointer.archive.json'
        if not pointer.exists():
            with contextlib.redirect_stdout(io.StringIO()):seal.seal(argparse.Namespace(data_root=data,archive_id=ARCHIVE,
                attempt=folder,seal_id=folder.name,role=role,maximum_bytes=4*1024**3,maximum_files=30000))
        verified(pointer,role);return pointer
    try:
        label='bound-group-0af2f8e0-'+a.node+'-01';group=data/'Experiments'/label;execution=read(group/'result.json')
        expected_node='MINIPC'if a.node=='n08'else'RYZEN7-5825U'
        need(execution['kind']=='axone_bound_runtime_node_group_execution' and execution['execution_node']==expected_node and
            execution['complete']is True and execution['all_owned_worker_jobs_closed']is True and
            execution['producer_root_commit']==a.producer_root and execution['compiled_root_commit']==ROOT and
            execution['archive_drive']['released']is True,'node_group_closed_execution_required')
        cache=Path(r'C:\Projects\nmsdk-axone-timelearner')
        subprocess.run([str(GIT),'-C',str(cache),'merge-base','--is-ancestor',a.producer_root,
            'origin/work/axone_timelearner/220-bound-parallel-control'],check=True,capture_output=True)
        contract=execution['contract_document']
        serial_pointer=data/contract['serial_native_pointer']['archive_relative'];sp,sf=verified(serial_pointer,'native')
        serial_runtime=read(sf/'runtime.json')
        for r in contract['producer_records']:
            raw=(group/'producer'/Path(r['workspace_path']).name).read_bytes();canonical=raw.replace(b'\r\n',b'\n')
            declared=subprocess.check_output([str(GIT),'-C',str(cache),'show',a.producer_root+':'+r['workspace_path']])
            need(canonical==declared and len(canonical)==r['canonical_lf_bytes'] and
                hashlib.sha256(canonical).hexdigest()==r['canonical_lf_sha256'],'node_group_captured_producer_not_published')
        need(files(group/'registry')==execution['registry_capture']['files'] and
            files(group/'producer')==execution['producer_capture'],'node_group_capture_inventory_changed')
        capability=read(group/'registry/capability.json');ledger=read(group/'registry/ledger.json')
        group_id=execution['group_id'];directory=group/'registry/groups'/group_id
        manifest=read(directory/'manifest.json');state=read(directory/'state.json');run=read(directory/'run-result.json')
        cases=['p'+str(i).zfill(2)for i in range(10)];limits=contract['execution_limits']
        need(capability['maximum_workers']==10 and capability['memory_capacity_bytes']==13*1024**3 and
            capability['coordinator_memory_bytes']==512*1024**2 and manifest['reserved_memory_bytes']==13*1024**3 and
            [w['case_id']for w in manifest['workers']]==cases and run['all_workers_completed']is True and
            run['all_owned_worker_jobs_closed']is True and state['state']=='closed' and
            state['closure']['mode']=='owned_jobs_closed' and len(state['closure']['jobs'])==10 and
            all(v['pids']==[]for v in state['closure']['jobs']) and len(ledger['allocations'])==1 and
            ledger['allocations'][0]['state']=='closed' and ledger['allocations'][0]['group_id']==group_id,
            'node_group_closed_outer_jobs_or_limits_missing')
        need(ledger['allocations'][0]['actual_output_bytes']==sum(r['bytes']for r in files(directory).values()),
            'node_group_registry_closed_byte_debit')
        group_pointer=sealed(group,'analysis');intervals={};rows=[];native_jobs=set()
        for i,case in enumerate(cases):
            attempt='bound-group-0af2f8e0-'+a.node+'-'+case+'-01';native=data/'NativeChecks'/attempt
            need(files(native)==execution['native_copies'][case]['files'],'node_group_native_copy_changed')
            pointer=sealed(native,'native');np,_=verified(pointer,'native');nv=read(native/'result.json')
            process=read(native/'native-gate/process/result.json');owned=read(native/'native-gate/process/owned-process.json')
            runtime=read(native/'runtime.json')
            need(runtime['source_closure']==serial_runtime['source_closure'] and runtime['source_closure']['root']['head']==ROOT and
                all(runtime[key]['sha256']==serial_runtime[key]['sha256']for key in ('executable','app_ini','compiler','windows_backend')) and
                sorted(r['sha256']for r in runtime['resolved_libraries'])==sorted(r['sha256']for r in serial_runtime['resolved_libraries']) and
                read(native/'runtime-files-before.json')==read(native/'runtime-files-after.json'),
                'node_group_binary_or_compiled_source_differs_from_serial_control')
            need(nv['native_checks_passed']is True and nv['execution_scope']=='windows_bound_runtime_parallel_m4_v1' and
                process['all_processes_closed']is True and process['execution']=='completed' and process['returncode']==0 and
                process['validity']=='valid' and process['cooperative_capture']=='completed' and
                process['runtime_provenance']=='loaded_files_captured' and not process['descendants_terminated'] and
                process['process_times']['creation_filetime']==owned['creation_filetime'],'node_group_real_native_closure')
            registration=read(directory/('registration-'+str(i)+'.json'));binding=registration['binding'];worker=manifest['workers'][i]
            inner_before=read(native/'native-gate/process/limits-before-exec.json');inner_after=read(native/'native-gate/process/limits-after.json')
            outer_before=read(directory/('w'+str(i))/'limits-before-exec.json');outer_after=read(directory/('w'+str(i))/'limits-after.json')
            need(applied_limits_unchanged(inner_before,inner_after,1024**3) and
                applied_limits_unchanged(outer_before,outer_after,1280*1024**2) and
                worker['memory_bytes']==1280*1024**2 and worker['maximum_processes']==8,
                'node_group_applied_inner_or_outer_limits_changed')
            before=read(native/'native-group-admission-before.json');after=read(native/'native-group-admission-after.json')
            need(before==after and before['case_id']==case and before['group_id']==group_id and
                before['worker_binding']==binding and binding['job_name']==worker['job_name'] and before['owner']==manifest['owner'] and
                before['caller_pid']==binding['pid'] and before['caller_kernel_job_membership_verified']is True and
                before['coordinator_lock_observed_held']is True,'node_group_actual_live_admission_missing')
            for r in before['external_data_inputs']:
                need(record(native/'admission-inputs'/(r['name']+'.json'))=={k:r[k]for k in ('bytes','sha256')},'node_group_admission_input_changed')
                relative=PureWindowsPath(r['path']).relative_to(PureWindowsPath(capability['directory']))
                need('..'not in relative.parts and record(group/'registry'/relative.as_posix())=={k:r[k]for k in ('bytes','sha256')},
                    'node_group_admission_not_from_captured_registry')
            outer=run['workers'][case];start,end=(int(process['process_times'][key])for key in ('creation_filetime','exit_filetime'))
            need(outer['job_name']==worker['job_name'] and outer['execution']=='completed' and outer['validity']=='valid' and outer['returncode']==0 and
                outer['all_processes_closed']is True and not outer['descendants_terminated'] and
                outer['process_times']['creation_filetime']==binding['creation_filetime'] and
                int(outer['process_times']['creation_filetime'])<=start<end<=int(outer['process_times']['exit_filetime']),
                'node_group_native_outside_owned_outer_interval')
            intervals[case]=[start,end];native_jobs.add(process['job_name'])
            ticket_path=data/'Reservations/MainDisk'/(attempt+'.json');ticket=read(ticket_path)
            with pool.transaction()as db:allocation=db.execute('SELECT state,closure_record FROM allocations WHERE token=?',(ticket['token'],)).fetchone()
            if allocation['state']=='reserved':pool.commit_closed(ticket['token'],np['total_bytes'],np)
            else:need(allocation['state']=='committed' and json.loads(allocation['closure_record'])==np,'node_group_native_capacity_changed')
            name=attempt+'-analysis-'+str(a.reader_number).zfill(2);analysis=data/'Experiments'/name;analysis_pointer=data/'Seals'/name/'pointer.archive.json'
            if not analysis_pointer.exists():
                if a.reader_number>1:
                    previous=data/'Seals'/(attempt+'-analysis-'+str(a.reader_number-1).zfill(2))/'pointer.archive.json'
                    pp,_=verified(previous,'analysis');need(pp['status']['analysis_complete']is False,'node_group_reader_retry_requires_failure')
                reservation=pool.reserve(name,'node_group_'+a.node+'_'+case+'_reader',ROOT,32*1024**2,str(uuid.uuid4()),purpose='analysis')
                entry=SDK/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15LocalFeedbackM4Control.py'
                args=['--data-root',str(data),'--archive-id',ARCHIVE,'--gate-pointer',str(pointer),
                    '--baseline-pointer',str(data/'Seals/local-m4-smoke-076e0260-01/pointer.archive.json'),
                    '--archive-adapter',str(a.archive_adapter),'--archive-adapter-sha256',record(a.archive_adapter)['sha256'],'--output',str(analysis)]
                with OwnedWorker(python=sys.executable,entry=entry,arguments=args,output=data/'Reviews'/(name+'-job'),
                    memory_bytes=2*1024**3,maximum_processes=8,maximum_wall_seconds=1200)as worker:job=worker.wait()
                analysis_pointer=sealed(analysis,'analysis');ap,_=verified(analysis_pointer,'analysis')
                pool.commit_analysis_closed(read(reservation)['token'],ap,job)
                need(job['execution']=='completed' and job['returncode']==0 and not job['descendants_terminated'],'node_group_individual_reader_failed')
            ap,af=verified(analysis_pointer,'analysis');proof=read(af/'result.json')
            need(proof['analysis_complete']is True and proof['windows']==9 and proof['samples_per_window']==30001 and
                proof['native_manifest_sha256']==np['manifest']['sha256'] and
                all(pair[key]['bytewise_equal']is True for pair in proof['trace_pairs']for key in ('trace','feedback_trace')),
                'node_group_full_nine_window_parity_failed')
            rows.append(dict(case_id=case,native_pointer=str(pointer),analysis_pointer=str(analysis_pointer),
                windows=proof['windows'],samples_per_window=proof['samples_per_window']))
        overlap=min(v[1]for v in intervals.values())-max(v[0]for v in intervals.values())
        need(len(native_jobs)==10 and overlap>0,'node_group_no_common_native_interval')
        report.update(analysis_complete=True,group_pointer=str(group_pointer),compiled_root_commit=ROOT,
            native_producer_root_commit=a.producer_root,parallel_workers=10,parallel_windows=90,
            serial_windows=9,total_qualification_windows=99,samples_per_window=30001,rows=rows,
            native_kernel_intervals=intervals,common_native_overlap_seconds=overlap/10**7,
            all_native_and_outer_jobs_closed=True,temporary_archive_drive_released=True)
    except Exception:report['error']=traceback.format_exc()
    with (output/'result.json').open('x')as stream:json.dump(report,stream,indent=2);stream.write('\n')
    print(json.dumps({k:v for k,v in report.items()if k not in ('rows','native_kernel_intervals')}))
    return 0 if report['analysis_complete']else 1


if __name__=='__main__':raise SystemExit(main())
