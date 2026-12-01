"""Join declared native M4 controls; verify raw rows and all kernel intervals."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import socket
import sys
import traceback


def need(value,reason):
    if not value: raise RuntimeError(reason)


def read(path): return json.loads(Path(path).read_bytes())
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path); value=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value); return value


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','execution-pointer','archive-adapter','output'): p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--archive-adapter-sha256',required=True); a=p.parse_args(); sys.dont_write_bytecode=True
    need(socket.gethostname().upper()=='AQUA3060' and sha(a.archive_adapter)==a.archive_adapter_sha256,
         'native_group_audit_server_and_adapter')
    adapter=module(a.archive_adapter,'native_group_audit_sealer')
    archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'; data,_,_=adapter.root_identity(a.data_root,archive)
    out=a.output.resolve(); need(out.is_relative_to(data/'Experiments') and not out.exists(),'native_group_audit_fresh_output')
    out.mkdir(parents=True)
    result={'kind':'axone_native_group_control_analysis','schema_version':1,'analysis_complete':False,
        'models_executed_by_reader':False,'scientific_matrix_executed':False,'classification_evaluated':False,
        'producer_sha256':sha(Path(__file__))}
    try:
        def verify(path,role):
            adapter.verify(argparse.Namespace(data_root=data,archive_id=archive,verify_pointer=path,
                maximum_bytes=16*1024**3,maximum_files=100000))
            pointer=read(path); need(pointer['status']['role']==role,'native_group_pointer_role')
            return pointer,data/pointer['attempt_relative']
        pointer,execution=verify(a.execution_pointer,'analysis'); report=read(execution/'result.json')
        count=report.get('parallel_workers',3);need(type(count) is int and count in (3,10),'native_group_declared_worker_count')
        names=['serial_0',*['parallel_'+str(i) for i in range(count)]]
        need(report['kind']=='axone_native_group_control_execution' and report['analysis_complete'] is True and
             report['native_controls_complete'] is True and set(report['cases'])==set(names),'native_group_actual_case_inventory')
        captures=read(execution/'group-capture.json'); directory=Path(captures['directory']).resolve(strict=True)
        need(directory.is_relative_to(data/'GroupWorkers'),'native_group_registry_capture_scope')
        actual={str(p.resolve()):p for p in directory.rglob('*') if p.is_file()}
        need(set(actual)=={r['path'] for r in captures['files']},'native_group_registry_namespace_changed')
        for r in captures['files']:
            path=actual[r['path']]; need(path.stat().st_size==r['bytes'] and sha(path)==r['sha256'],
                                      'native_group_registry_capture_changed')
        group=read(execution/'group-run.json'); manifest=read(directory/'groups'/report['group_id']/'manifest.json')
        state=read(directory/'groups'/report['group_id']/'state.json')
        need(group['all_owned_worker_jobs_closed'] is True and group['all_workers_completed'] is True and
             state['state']=='closed' and state['closure']['mode']=='owned_jobs_closed' and
             all(r['pids']==[] for r in state['closure']['jobs']) and len(state['closure']['jobs'])==count,
             'native_group_outer_closure_missing')
        expected_native_id='P5LocalM4/AxoneLocalM4Study.MeasuresEveryLocalEventAndExportsTheFinalFrozenGraph/aligned_teacher_frozen'
        native_jobs=[]; intervals={}; raw_reference=None; trace_rows=[]; source=None; closure=None
        runtime_directories=set()
        for case in names:
            row=report['cases'][case]; native_path=Path(row['native_pointer']['path']); analysis_path=Path(row['analysis_pointer']['path'])
            request_path=Path(row['request']['path'])
            need(request_path.is_relative_to(execution) and request_path.stat().st_size==row['request']['bytes'] and
                 sha(request_path)==row['request']['sha256'],'native_group_request_changed')
            request=read(request_path)
            native,gate=verify(native_path,'native'); status=native['status']
            need(status['native_checks_passed'] is True and status['process_closure']=='bound_windows_job_closed' and
                 status['process_evidence']['runtime_provenance']=='loaded_files_captured' and
                 status['process_evidence']['cooperative_capture']=='completed','native_group_case_capture_or_closure')
            analysis,folder=verify(analysis_path,'analysis'); proof=read(folder/'result.json')
            rt=read(gate/'runtime.json'); current=Path(rt['windows_source_root']).resolve(strict=True)
            runtime_directory=Path(request['runtime']).resolve(strict=True)
            need(Path(rt['executable']['path']).parent==runtime_directory and runtime_directory not in runtime_directories,
                 'native_group_private_runtime_reused'); runtime_directories.add(runtime_directory)
            if source is None:
                source=current; closure=rt['source_closure']; sys.path.insert(0,str(source))
                codec=module(source/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalStudy.py','native_group_raw_codec')
            need(current==source and rt['source_closure']==closure and closure['root']['head']==report['root_commit'],
                 'native_group_mixed_compiled_source')
            need(proof['kind']=='axone_local_feedback_m4_control_analysis' and proof['analysis_complete'] is True and
                 proof['producer_sha256']==sha(source/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15LocalFeedbackM4Control.py') and
                 proof['windows']==9 and proof['samples_per_window']==30001 and
                 proof['native_manifest_sha256']==native['manifest']['sha256'] and
                 proof['baseline_manifest_sha256']=='688a2471bab154982bf51297639f981c43f3dae915ae1b9d386ed1baec444eb9',
                 'native_group_individual_full_trace_audit')
            verdict=read(gate/'result.json'); recipe=read(gate/'source-protocol.json')
            need(verdict['selected_test_id']==expected_native_id and verdict['expected_cases']==1 and
                 recipe['protocol_id']=='P5-local-m4-observer-control-v3','native_group_declared_control_changed')
            process=read(gate/'native-gate/process/result.json'); owned=read(gate/'native-gate/process/owned-process.json')
            need(process['all_processes_closed'] is True and process['validity']=='valid' and process['execution']=='completed' and
                 process['process_times']['creation_filetime']==owned['creation_filetime'],'native_group_inner_job_invalid')
            intervals[case]=[int(process['process_times'][k]) for k in ('creation_filetime','exit_filetime')]
            need(intervals[case][1]>=intervals[case][0]>0,'native_group_invalid_kernel_interval')
            native_jobs.append(process['job_name'])
            if case.startswith('parallel_'):
                before=read(gate/'native-group-admission-before.json'); after=read(gate/'native-group-admission-after.json')
                need(before==after and before['case_id']==case and before['group_id']==report['group_id'] and
                     before['caller_kernel_job_membership_verified'] is True and before['coordinator_lock_observed_held'] is True,
                     'native_group_live_slot_admission_missing')
                worker=next(w for w in manifest['workers'] if w['case_id']==case)
                need(before['worker_binding']['job_name']==worker['job_name'],'native_group_wrong_outer_job')
            base=gate/'native-gate/native/AxoneLocalM4/aligned_teacher_frozen'; study=read(base/'study.json')
            records={r['path']:r for r in study['artifacts']}; payloads=[]
            need(len(study['index'])==9,'native_group_nine_complete_windows_required')
            for i,window in enumerate(study['index']):
                need(window['id']=='train'+str(i),'native_group_window_order')
                for field in ('trace','feedback_trace'):
                    raw=codec.payload(base,records[window[field]['path']]); need(len(raw.splitlines())==30002,
                        'native_group_missing_physical_rows'); payloads.append(raw)
            if raw_reference is None: raw_reference=payloads
            need(payloads==raw_reference,'native_group_parallel_trace_differs_from_serial')
            trace_rows.append({'case_id':case,'native_manifest_sha256':native['manifest']['sha256'],
                'windows':9,'samples_per_window':30001,'trace_sha256':[hashlib.sha256(raw).hexdigest() for raw in payloads]})
        need(len(set(native_jobs))==count+1,'native_group_reused_inner_job')
        serial=read(execution/'serial-process/result.json')
        need(serial['all_processes_closed'] is True and serial['validity']=='valid' and serial['execution']=='completed',
             'native_group_serial_outer_job_not_closed')
        parallel=[intervals[n] for n in names[1:]]
        need(intervals['serial_0'][1]<=min(r[0] for r in parallel),'native_group_serial_reference_order')
        need(max(r[0] for r in parallel)<min(r[1] for r in parallel),'native_group_all_declared_native_processes_did_not_overlap')
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        need(source_closure(source)==closure,'native_group_sdk_changed_during_audit')
        result.update(analysis_complete=True,group_execution_accepted_for_m4_control=True,maximum_verified_workers=count,
            source_commit=report['root_commit'],actual_native_cases=count+1,windows=9*(count+1),samples_per_window=30001,
            native_process_intervals_filetime=intervals,all_declared_native_processes_overlapped=True,
            all_parallel_physical_traces_equal_serial_and_legacy=True,trace_rows=trace_rows,
            algorithm_speedup_measured=False,main_P4_P6_group_dispatch_accepted=False,
            execution_manifest_sha256=pointer['manifest']['sha256'])
        serial_seconds=(intervals['serial_0'][1]-intervals['serial_0'][0])/1e7
        group_seconds=(max(v[1] for v in parallel)-min(v[0] for v in parallel))/1e7
        need(serial_seconds>0 and group_seconds>0,'native_group_positive_elapsed_intervals')
        result['throughput']={'serial_native_seconds':serial_seconds,'parallel_group_native_seconds':group_seconds,
            'parallel_windows':count*9,'serial_windows':9,'observed_window_throughput_ratio':count*serial_seconds/group_seconds,
            'scope':'native_process_elapsed_including_startup_and_IO_not_isolated_algorithm_speed'}
        result['three_native_processes_overlapped' if count==3 else 'ten_native_processes_overlapped']=True
    except Exception: result.update(analysis_complete=False,error=traceback.format_exc())
    (out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:result.get(k) for k in ('analysis_complete','maximum_verified_workers','actual_native_cases','error')}))
    return 0 if result['analysis_complete'] else 1


if __name__=='__main__': raise SystemExit(main())
