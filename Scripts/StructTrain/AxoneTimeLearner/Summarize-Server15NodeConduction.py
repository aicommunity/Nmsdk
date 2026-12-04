"""Join all 468 independently audited P1 cases without executing a model."""
from __future__ import annotations
import argparse
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback

SDK=Path(r'C:\Projects\nmsdk-axone-sdks\2afbe214')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CTL=Path(r'C:\Projects\nmsdk-axone-control')
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
ROOT='2afbe2145151b9f11f9a93649ec1d3a34cb1ae77'
NATIVE='08c632e035c2945b5aa6b1d5659cd2919dae86c1'
READERS={'a3d4a8366c637e1d8c81df0806b03cc804af6aa4','262d37bad9b5a0607ed038b75c2b94e423d96dae'}
FAILED_CASE='historical_grid_chain_f40000_n3_span100_d0ms_r2'
FAILED_ATTEMPT='p1n-2afbe214-425-01'


def need(v,r):
    if not v:raise RuntimeError(r)
def read(p):return json.loads(Path(p).read_bytes())
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--summary-reservation',type=Path,required=True)
    p.add_argument('--retain-reviewed-b042-failure',action='store_true',
        help='Keep original missing process result as unknown; never count it as a valid capture or rerun it.')
    a=p.parse_args()
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','node_p1_summary_server15')
    sys.dont_write_bytecode=True;sys.path.insert(0,str(SDK));os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','')
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
    from Scripts.StructTrain.AxoneTimeLearner import conduction_operating_envelope as e
    from Scripts.StructTrain.AxoneTimeLearner.conduction_envelope_audit import repeat_summary
    from Scripts.StructTrain.AxoneTimeLearner import conduction_primary_claim as claims
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    seal=load('node_p1_summary_archive',Path(__file__).parent/'Seal-Server15Attempt.py')
    data,_,_=seal.root_identity(DATA,'7d37d9df-beda-4bdd-9cc2-7068e364f154')
    out=a.output.resolve();need(not out.exists() and out.is_relative_to(data/'Experiments'),'node_p1_summary_fresh_output');out.mkdir()
    result=dict(kind='axone_node_conduction_matrix_analysis',schema_version=1,analysis_complete=False,
        models_executed=False,learning_performed=False,classification_evaluated=False,scientific_matrix_conditions=468,
        producer=file_record(Path(__file__)))
    try:
        before=source_closure(SDK);need(before['root']['head']==ROOT,'node_p1_summary_frozen_sdk')
        originals={c['id']:c for c in e.cases(SDK)};need(len(originals)==468,'node_p1_summary_original_inventory')
        rows=[];parents=[];seen=set();nodes={};summaries={};pair_nodes={};retained_failures=[]
        trees={m:subprocess.check_output([str(GIT),'-C',str(SDK/m),'rev-parse','HEAD^{tree}'],creationflags=0x08000000).decode().strip()
            for m in ('Libraries/Nmsdk-PulseLib','Rdk')}
        cpp=e.source_record(SDK,'Tests/Integration/Libraries/Test_PulseLib_AxoneBurstDiagnostic.cpp')['canonical_lf_sha256']
        for i in range(47):
            gid=f'p1-node-b{i:03}';candidates=sorted((data/'Seals').glob(gid+'-analysis-*/pointer.archive.json'))
            need(bool(candidates),'node_p1_summary_missing_reader:'+gid);path=candidates[-1]
            with contextlib.redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=data,
                archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',verify_pointer=path,maximum_bytes=256*1024**2,maximum_files=30000))
            ptr=read(path);reviewed=a.retain_reviewed_b042_failure and gid=='p1-node-b042'
            need(ptr['status']['analysis_complete'] is (not reviewed),'node_p1_summary_latest_reader_negative:'+gid)
            analysis=read(data/ptr['attempt_relative']/'result.json');group=read(data/'Dispatch/P1/node-envelope-v1'/gid/'group.json')
            need(analysis['kind']=='axone_node_conduction_analysis' and analysis['analysis_complete'] is (not reviewed) and
                analysis['group_id']==gid and analysis['compiled_root_commit']==ROOT and
                analysis['original_native_producer_root']==NATIVE and analysis['analysis_producer_root'] in READERS and
                len(analysis['rows'])==(9 if reviewed else (8 if i==46 else 10)) and
                len(group['slots'])==(8 if i==46 else 10) and
                (reviewed or not analysis['failed_cases']),
                'node_p1_summary_reader_scope:'+gid)
            expected={r['case_id'] for r in group['slots']}
            if reviewed:
                failures=analysis['failed_cases'];native=data/'NativeChecks'/FAILED_ATTEMPT
                need(len(failures)==1 and failures[0]['case_id']==FAILED_CASE and
                    failures[0]['attempt_id']==FAILED_ATTEMPT and 'FileNotFoundError' in failures[0]['error'] and
                    not (native/'native-gate/process/result.json').exists(), 'node_p1_summary_reviewed_failure_changed')
                original_result=read(native/'result.json')
                need(original_result['native_checks_passed'] is False and original_result['complete'] is False and
                    'incomplete_windows_job_membership' in original_result['error'],
                    'node_p1_summary_original_native_failure_changed')
                group_pointer=Path(analysis['group_pointer'])
                with contextlib.redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=data,
                    archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',verify_pointer=group_pointer,
                    maximum_bytes=4*1024**3,maximum_files=30000))
                execution=read(data/read(group_pointer)['attempt_relative']/'result.json')
                need(execution['all_owned_worker_jobs_closed'] is True and execution['archive_drive']['released'] is True and
                    execution['complete'] is False, 'node_p1_summary_failed_group_real_closure')
                # Check every retained byte against the original consolidation inventory.
                import hashlib
                actual={p.relative_to(native).as_posix():dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
                    for p in native.rglob('*') if p.is_file()}
                need(actual==execution['native_copies'][FAILED_CASE]['files'],'node_p1_summary_failed_native_copy_changed')
                c=originals[FAILED_CASE];claim=claims.existing(CTL/'conduction-envelope-primary-claims-v1',c,trees,cpp,ROOT,FAILED_ATTEMPT)
                retained_failures.append(dict(id=FAILED_CASE,attempt_id=FAILED_ATTEMPT,capture_valid=False,
                    cold_repeat_group=c['cold_repeat_group'],cold_repeat_index=c['cold_repeat_index'],
                    scientific_outcome='unknown_original_native_process_result_missing',
                    original_failure_promoted=False,model_repeated=False,native_execution_attested=False,
                    original_native_result=file_record(native/'result.json'),permanent_claim=file_record(claim),
                    consolidated_inventory=actual,group_pointer=file_record(group_pointer)))
                expected=expected-{FAILED_CASE}
            need({r['id'] for r in analysis['rows']}==expected and not seen.intersection(expected),'node_p1_summary_duplicate_or_wrong_group')
            parents.append(dict(group_id=gid,analysis_pointer=file_record(path),manifest_sha256=ptr['manifest']['sha256'],
                analysis_producer_root=analysis['analysis_producer_root']))
            for row in analysis['rows']:
                c=originals[row['id']];need(row['capture_valid'] is True and all(row[k]==c[k] for k in
                    ('id','family','carrier','frequency_hz','segments','delay_s','cold_repeat_group','cold_repeat_index')),
                    'node_p1_summary_science_changed')
                attempt=Path(row['native_pointer']).parent.name
                claim=claims.existing(CTL/'conduction-envelope-primary-claims-v1',c,trees,cpp,ROOT,attempt)
                need(read(claim)['claim_key']==claims.identity(c,trees,cpp)[0],'node_p1_summary_permanent_claim')
                key=(c['family'],c['carrier'],c['frequency_hz'],c['segments'],c.get('historical_span_ms'),c['delay_s'])
                summary=summaries.setdefault(key,dict(conditions=0,input_events=0,output_events=0,complete_one_to_one_cases=0))
                summary['conditions']+=1;summary['input_events']+=row['input_count'];summary['output_events']+=row['output_count']
                summary['complete_one_to_one_cases']+=row['association']['complete_one_to_one']
                nodes[row['execution_node']]=nodes.get(row['execution_node'],0)+1
                pair_nodes.setdefault(row['cold_repeat_group'],set()).add(row['execution_node'])
                rows.append(row);seen.add(row['id'])
        valid_count=len(rows);rows.extend(retained_failures);seen.update(r['id'] for r in retained_failures)
        need(seen==set(originals) and len(rows)==468 and len(retained_failures)==int(a.retain_reviewed_b042_failure),
            'node_p1_summary_complete_unique_inventory')
        repeated=repeat_summary(rows)
        repeated['groups_spanning_multiple_nodes']=sum(len(v)>1 for v in pair_nodes.values())
        repeated['unequal_repeats_must_not_be_interpreted_as_independent_neural_randomness']=True
        pool=DiskCapacity(CTL/'node-conduction-primary-capacity-v1')
        ticket=read(a.summary_reservation)
        pool.admit(a.summary_reservation,case_id='p1_full_matrix_summary',root_commit=ROOT,
            storage_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',minimum_bytes=256*1024**2,purpose='analysis')
        need(ticket['attempt_id']==out.name,'node_p1_summary_own_reservation')
        with pool.transaction() as db:
            quantities=pool.quantities(db)
            pending=[dict(r) for r in db.execute("SELECT attempt_id,requested FROM allocations WHERE state='reserved'")]
        allowed={out.name}|({FAILED_ATTEMPT} if retained_failures else set())
        need({r['attempt_id'] for r in pending}==allowed,'node_p1_summary_unresolved_other_disk_reservations')
        need(source_closure(SDK)==before,'node_p1_summary_sdk_changed')
        (out/'conditions.json').write_text(json.dumps(rows,indent=2)+'\n')
        (out/'cold-repeats.json').write_text(json.dumps(repeated,indent=2)+'\n')
        result.update(analysis_complete=True,accepted_conditions=valid_count,accounted_conditions=468,
            unknown_capture_conditions=len(retained_failures),all_native_captures_valid=not retained_failures,
            retained_failures=[{k:v for k,v in r.items() if k!='consolidated_inventory'} for r in retained_failures],
            failed_native_quantity_reservation_retained=bool(retained_failures),pending_reservations=pending,
            parents=parents,repeat_summary={k:v for k,v in repeated.items() if k!='groups'},
            execution_nodes=nodes,quantities=quantities,conditions=file_record(out/'conditions.json'),cold_repeats=file_record(out/'cold-repeats.json'),
            summary=[dict(family=k[0],carrier=k[1],frequency_hz=k[2],segments=k[3],historical_span_ms=k[4],delay_s=k[5],**v)
                for k,v in sorted(summaries.items(),key=lambda item:str(item[0]))],
            cpp_or_library_source_changed=False,primary_claims_released=False,
            final_carrier_selection_performed=False)
    except Exception:result['error']=traceback.format_exc()
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('parents','summary')}))
    return 0 if result['analysis_complete'] else 1


if __name__=='__main__':raise SystemExit(main())
