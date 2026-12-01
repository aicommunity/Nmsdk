"""Read back accepted observer evidence without executing or repeating a model."""
from __future__ import annotations
import argparse
from contextlib import redirect_stdout
from datetime import datetime,timezone
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import socket
import sys
import traceback
import xml.etree.ElementTree as ET

CONTROL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
ROOT='fb3d668121eb8342a1738aab334d40469a2c33fd';ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'
PREFIXES=[('local-feedback-observer-full',61),('cold-feedback-full',11),('main-axone-admission-full',9),
          ('main-evaluation-admission-full',9),('local-m4-observer-control-full',1)]
ANALYSES=('local-feedback-observer-full','cold-feedback-full','local-m4-observer-control-full')
def need(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(path.read_bytes())
def record(path):
    raw=path.read_bytes();return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--archive-adapter',type=Path,required=True);p.add_argument('--archive-adapter-sha256',required=True)
    p.add_argument('--allow-completed-analysis-seal-recovery',action='store_true')
    a=p.parse_args();sys.dont_write_bytecode=True
    need(socket.gethostname().upper()=='AQUA3060','server15_required')
    out=a.output.resolve();need(out.is_relative_to(CONTROL) and not out.exists(),'fresh_acceptance_snapshot_required');out.mkdir()
    result={'kind':'axone_feedback_observer_acceptance_snapshot','schema_version':1,'complete':False,
            'models_executed':False,'full_P5_accepted':False,'all_five_durations_executed':False,
            'source_root_commit':ROOT,'producer_sha256':record(Path(__file__))['sha256'],
            'recorded_utc':datetime.now(timezone.utc).isoformat()}
    try:
        state=read(CONTROL/'feedback-observer-sequence-01/state.json')
        need(state['root_commit']==ROOT and state['finished'] is True,'observer_sequence_not_terminal')
        need(record(a.archive_adapter)['sha256']==a.archive_adapter_sha256,'acceptance_archive_adapter_changed')
        spec=importlib.util.spec_from_file_location('observer_snapshot_archive',a.archive_adapter)
        adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter);adapter.root_identity(DATA,ARCHIVE)
        if state['complete'] is not True:
            need(a.allow_completed_analysis_seal_recovery and state['error']=='Traceback (most recent call last):',
                 'explicit_completed_analysis_seal_recovery_required')
            old_path=CONTROL/'Seal-Server15Attempt-all-spans-v1.py'
            need(record(old_path)['sha256']=='1f24228d2aaa8b62d3619ce55755cadf4105de735a6f7f599d78de038d3b5706',
                 'original_archive_adapter_changed')
            spec0=importlib.util.spec_from_file_location('original_observer_snapshot_archive',old_path)
            old_adapter=importlib.util.module_from_spec(spec0);spec0.loader.exec_module(old_adapter)
            folder=DATA/'Experiments/local-m4-observer-control-full-fb3d6681-01-analysis-01'
            need(read(folder/'result.json')['analysis_complete'] is True,'only_completed_analysis_may_be_sealed')
            try:old_adapter.terminal(folder,'analysis')
            except RuntimeError as error:need(str(error)=='analysis_not_terminal','original_failure_was_not_kind_registration')
            else:raise RuntimeError('original_adapter_accepts_this_report_no_registration_recovery_needed')
            need(adapter.terminal(folder,'analysis')['analysis_complete'] is True,'corrected_adapter_did_not_register_completed_analysis')
            result['recovered_only_archive_kind_registration']=True
        result.update(original_sequence_complete=state['complete'],original_sequence_state=record(CONTROL/'feedback-observer-sequence-01/state.json'),
                      original_sequence_state_modified=False,analysis_reexecuted=False)
        def verified(attempt_id,native):
            pointer_path=DATA/'Seals'/attempt_id/'pointer.archive.json'
            with redirect_stdout(io.StringIO()):
                adapter.verify(argparse.Namespace(data_root=DATA,archive_id=ARCHIVE,verify_pointer=pointer_path,
                    maximum_bytes=8*1024**3,maximum_files=20000))
            pointer=read(pointer_path);status=pointer['status']
            if native:
                e=status['process_evidence']
                need(status['role']=='native' and status['native_checks_passed'] is True and status['validity']=='valid' and
                     status['process_closure']=='bound_windows_job_closed' and e['runtime_provenance']=='loaded_files_captured' and
                     e['cooperative_capture']=='completed','snapshot_native_not_accepted')
            else:need(status['role']=='analysis' and status['analysis_complete'] is True,'snapshot_analysis_not_accepted')
            folder=DATA/pointer['attempt_relative']
            return folder,{'pointer_relative':pointer_path.relative_to(DATA).as_posix(),**record(pointer_path),
                           'manifest_sha256':pointer['manifest']['sha256'],'files':pointer['file_count'],
                           'total_bytes':pointer['total_bytes'],'status':status}
        natives=[];times={}
        for prefix,count in PREFIXES:
            attempt_id=prefix+'-fb3d6681-01';folder,entry=verified(attempt_id,True)
            verdict=read(folder/'result.json');runtime=read(folder/'runtime.json')
            tests=list(ET.parse(folder/'native-gate/native.xml').iter('testcase'))
            need(verdict['expected_cases']==len(tests)==count and
                 runtime['source_closure']['root']['head']==ROOT,'snapshot_native_scope_changed')
            entry.update(attempt_id=attempt_id,native_cases=count,protocol_id=read(folder/'source-protocol.json')['protocol_id'])
            for test in tests:
                need(test.get('result')=='completed' and test.get('status')=='run' and not list(test.iter('failure')) and
                     not list(test.iter('skipped')),'snapshot_native_xml_changed')
                times[test.get('classname')+'.'+test.get('name')]=float(test.get('time'))
            if count==1:entry['test_elapsed_seconds']=float(tests[0].get('time'))
            natives.append(entry)
        analyses=[];reports={}
        for prefix in ANALYSES:
            attempt_id=prefix+'-fb3d6681-01-analysis-01';folder,entry=verified(attempt_id,False);report=read(folder/'result.json')
            need(report['analysis_complete'] is True,'snapshot_analysis_incomplete')
            entry.update(attempt_id=attempt_id,result=record(folder/'result.json'));analyses.append(entry);reports[prefix]=report
        engineering=reports['local-feedback-observer-full'];control=reports['local-m4-observer-control-full']
        need(engineering['native_group_cases']==61 and len(engineering['rows'])==9 and
             sum(row['complete_windows'] for row in engineering['rows'])==52 and len(engineering['observer_pairs'])==2 and
             all(row['primary_bytewise_equal'] and row['numerical_journals_equal'] for row in engineering['observer_pairs']) and
             control['windows']==9 and len(control['trace_pairs'])==9 and
             all(row['trace']['bytewise_equal'] and row['feedback_trace']['bytewise_equal'] for row in control['trace_pairs']),
             'snapshot_complete_observer_and_M4_proofs_required')
        baseline,old=verified('local-m4-smoke-076e0260-01',True)
        need(old['manifest_sha256']==control['baseline_manifest_sha256'],'snapshot_M4_baseline_changed')
        old_tests=list(ET.parse(baseline/'native-gate/native.xml').iter('testcase'));need(len(old_tests)==1,'snapshot_baseline_not_one_case')
        observed=natives[-1]['test_elapsed_seconds'];reference=float(old_tests[0].get('time'))
        result.update(complete=True,native_groups=natives,analysis_groups=analyses,audited_engineering_windows=52,
                      engineering_pairs=engineering['observer_pairs'],M4_windows_bytewise_equal=9,
                      measured_M4_test_seconds={'reference':reference,'revision_observers':observed,'reference_over_observed':reference/observed,
                          'scope':'Entire serialized nine-window engineering test, including setup and output; not a neural learning speedup.'},
                      local_pair_test_seconds={name:time for name,time in times.items() if name.startswith('AxoneLocalPhysicalCheck.') and 'IdentityTrace' in name})
    except Exception as error:result.update(error=str(error),traceback=traceback.format_exc())
    result['finished_utc']=datetime.now(timezone.utc).isoformat()
    (out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({key:result.get(key) for key in ('complete','audited_engineering_windows','M4_windows_bytewise_equal','measured_M4_test_seconds','error')}))
    return 0 if result['complete'] else 1

if __name__=='__main__':raise SystemExit(main())
