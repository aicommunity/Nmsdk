"""Bind P6 v5 only after its exact controls; preserve all thirty v2/v3/v4 claims."""
import argparse
from contextlib import redirect_stdout
from decimal import Decimal, ROUND_CEILING
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import traceback
from types import SimpleNamespace

CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWNER=CONTROL/'lineage-evaluation-memory-v5-control-01'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'


def need(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def predecessor(root,launch_sha,owner_directory=OWNER):
    need(sha(owner_directory/'launch.json')==launch_sha,'lineage_control_launch_changed')
    owner=read(owner_directory/'launch.json');state=read(owner_directory/'state.json')
    need(owner['root_commit']==state['root_commit']==root and owner['process_id']==state['process_id'],
         'lineage_control_owner_changed')
    command="Get-CimInstance Win32_Process -Filter 'ProcessId="+str(owner['process_id'])+"' | ForEach-Object { $_.CreationDate.ToUniversalTime().ToString('o') }"
    actual=subprocess.run(['powershell.exe','-NoProfile','-Command',command],capture_output=True,check=True,
        creationflags=subprocess.CREATE_NO_WINDOW).stdout.decode().strip()
    need(actual!=owner['process_creation_utc'],'lineage_control_owner_still_live')
    need(state['finished'] is True and all(state[k] is True for k in
        ('complete','build_complete','declaration_admission_complete','actual_ten_worker_control_complete'))
        and state['scientific_evaluation_started'] is False and state['new_training'] is False,
        'lineage_actual_closed_controls_required')
    return owner


def claims_snapshot(folder=None):
    folder=Path(folder) if folder is not None else CONTROL/'all-span-local-evaluation-claims-v1';rows={};counts={}
    need(folder.is_dir() and not folder.is_symlink() and not folder.is_junction(),'lineage_claim_registry')
    for path in folder.glob('*/claim.json'):
        need(not path.is_symlink() and not path.parent.is_symlink() and not path.parent.is_junction(),'lineage_claim_alias')
        value=read(path);protocol=value['primary_identity']['protocol_id'];case=value['primary_identity']['condition_id']
        need(protocol in ('P6-all-spans-local-m4-evaluation-v2','P6-all-spans-local-m4-evaluation-v3',
                          'P6-all-spans-local-m4-evaluation-v4') and
             value['claim_key']==path.parent.name,'lineage_previous_claim_scope_or_new_primary_already_claimed')
        identity=value['primary_identity']
        need(set(identity)=={'protocol_id','condition_id','training_native_manifest_sha256','training_archive_raw_sha256'} and
             all(type(identity[k]) is str and re.fullmatch('[0-9a-f]{64}',identity[k]) for k in
                 ('training_native_manifest_sha256','training_archive_raw_sha256')),'lineage_previous_claim_identity')
        raw=json.dumps(identity,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
        need(hashlib.sha256(raw).hexdigest()==value['claim_key'],'lineage_previous_claim_key_changed')
        key=protocol+'/'+case;need(key not in rows,'lineage_duplicate_claim')
        rows[key]=dict(path=str(path),sha256=sha(path));counts[protocol]=counts.get(protocol,0)+1
    need(counts=={'P6-all-spans-local-m4-evaluation-v2':10,'P6-all-spans-local-m4-evaluation-v3':10,
                 'P6-all-spans-local-m4-evaluation-v4':10},'lineage_previous_thirty_claims_required')
    return rows


def concurrent_wall_forecast(seal):
    """Use sealed process times, including startup/I/O, not CSV mtimes."""
    def verified(path):
        with redirect_stdout(io.StringIO()):seal.verify(SimpleNamespace(data_root=DATA,
            archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',verify_pointer=path,
            maximum_bytes=64*1024**3,maximum_files=1000000))
        return read(path)
    cal=verified(DATA/'Seals/p6-interrupted-calibration-d72d40bf-analysis-02/pointer.archive.json')
    need(cal['manifest']['sha256']=='f9408dc14bf277ebc31341905424a5f00c40f098560ec874c30f187a4aac6061',
         'wall_forecast_calibration_parent_changed')
    analysis=read(DATA/cal['attempt_relative']/'result.json');cases={c['case_id']:c for c in analysis['cases']}
    need(analysis['analysis_complete'] is True and analysis['complete_calibrations']==8,'wall_forecast_complete_calibration_required')
    observations=[];intervals=[]
    for number in range(20,30):
        pointer=verified(DATA/'Seals'/f'alme-d72d40bf-{number:03d}-01'/'pointer.archive.json')
        gate=DATA/pointer['attempt_relative'];case=read(gate/'result.json')['selected_test_id'].rsplit('/',1)[-1]
        need(pointer['manifest']['sha256']==cases[case]['native_manifest_sha256'] and
            pointer['status']['process_closure']=='bound_windows_job_closed','wall_forecast_original_closed_native_required')
        path=gate/'native-gate/process/result.json';process=read(path);times=process['process_times']
        intervals.append((int(times['creation_filetime']),int(times['exit_filetime'])))
        need(process['all_processes_closed'] is True and type(process['wall_seconds']) in (int,float)
            and math.isfinite(process['wall_seconds']) and process['wall_seconds']>0,'wall_forecast_process_measurement_required')
        if cases[case]['calibration_reuse_verified']:
            need(cases[case]['windows']==17,'wall_forecast_complete_window_inventory')
            observations.append(dict(case_id=case,complete_windows=17,whole_process_wall_seconds=process['wall_seconds'],
                process_record_sha256=sha(path),native_manifest_sha256=pointer['manifest']['sha256']))
    need(len(observations)==8 and max(a for a,b in intervals)<min(b for a,b in intervals),
         'wall_forecast_ten_process_overlap_required')
    proxy=max(Decimal(str(v['whole_process_wall_seconds']))/v['complete_windows'] for v in observations)
    uncapped=int((proxy*317*2+900).to_integral_value(rounding=ROUND_CEILING))
    return dict(kind='axone_p6_concurrent_whole_process_wall_forecast',schema_version=1,
        observed_protocol_id='P6-all-spans-local-m4-evaluation-v3',observed_span_ms=25,observed_concurrent_processes=10,
        source_calibration_manifest_sha256=cal['manifest']['sha256'],observations=observations,
        includes_startup_and_io=True,isolated_algorithm_time_measured=False,current_v5_cost_measured=False,
        maximum_windows=317,safety_factor=2,additional_seconds=900,uncapped_wall_seconds=uncapped,
        recommended_wall_seconds=min(86400,max(1800,uncapped)),wall_forecast_capped=uncapped>86400)


def apply_wall_forecast(evaluation,generated,files,forecast):
    """Only execution metadata changes; update every affected content reference."""
    index_name=evaluation.RUNTIME+'conditions.json';protocol_name=evaluation.BASE+'protocols/'+evaluation.PROTOCOL+'.json'
    index=read(generated/index_name);changed=set();walls=set()
    for case_id,record in index['configurations'].items():
        name=record['workspace_path'];value=read(generated/name);before=evaluation.source_projection(value)
        limits=value['execution_limits'];previous=limits['maximum_wall_seconds']
        uncapped=max(limits['uncapped_wall_forecast_seconds'],forecast['uncapped_wall_seconds'])
        wall=max(previous,min(86400,uncapped));walls.add(wall)
        limits.update(maximum_wall_seconds=wall,uncapped_wall_forecast_seconds=uncapped,
            wall_forecast_capped=uncapped>86400,resource_rule=limits['resource_rule']+'-observed-ten-process-wall-v1')
        value['resource_forecast_basis']['concurrent_whole_process_observation']=forecast
        need(evaluation.source_projection(value)==before and limits['maximum_memory_bytes']==1024**3,
             'wall_forecast_must_preserve_scientific_design_and_memory')
        files[name]=evaluation.encoded(value);(generated/name).write_bytes(files[name]);changed.add(name)
        index['configurations'][case_id]=evaluation.source_record(generated,name)
    need(len(changed)==50 and len(walls)==1,'wall_forecast_complete_fifty_case_scope')
    files[index_name]=evaluation.encoded(index);(generated/index_name).write_bytes(files[index_name]);changed.add(index_name)
    protocol=read(generated/protocol_name)
    for number,record in enumerate(protocol['source_records']):
        if record['workspace_path'] in changed:protocol['source_records'][number]=evaluation.source_record(generated,record['workspace_path'])
    files[protocol_name]=evaluation.encoded(protocol);(generated/protocol_name).write_bytes(files[protocol_name])
    need(len(files)==57 and len({r['workspace_path']for r in protocol['source_records']})==len(protocol['source_records']),
         'wall_forecast_must_preserve_runtime_file_inventory')
    return next(iter(walls))


def main(args):
    sys.dont_write_bytecode=True
    need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',args.control_root_commit)
        and re.fullmatch('[0-9a-f]{64}',args.control_launch_sha256),'server15_exact_control_identity')
    git=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
    os.environ['PATH']=str(git.parent)+os.pathsep+os.environ.get('PATH','')
    os.environ.update(GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',
        GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false',GIT_TERMINAL_PROMPT='0')
    root=args.control_root_commit;source=Path(r'C:\Projects\nmsdk-axone-sdks')/root[:8];output=args.output.resolve()
    need(output.parent==CONTROL and not output.exists(),'lineage_fresh_binding_scope')
    owner=predecessor(root,args.control_launch_sha256)
    sys.path.insert(0,str(source));sys.path.insert(0,str(source/SCRIPTS))
    import all_span_local_evaluation as evaluation
    import run_all_span_local_evaluation_pipeline as pipeline
    import local_evaluation_group_publication as publication
    from Scripts.StructTrain.AxoneTimeLearner import main_group_admission as control
    result=dict(kind='axone_lineage_evaluation_recovery_runtime_binding',schema_version=1,
        root_commit=root,analysis_complete=False,models_executed=False,new_training=False,classification_evaluated=False,
        producer_sha256=sha(__file__),control_launch_sha256=args.control_launch_sha256,control_owner=owner)
    with pipeline.exclusive_dispatch(CONTROL/'local-evaluation-admission-worker.lock'):
        output.mkdir()
        try:
            before=claims_snapshot()
            need(not(DATA/'Locks/native-worker.lock.group-active.json').exists(),'lineage_unclosed_native_group')
            need(evaluation.PROTOCOL=='P6-all-spans-local-m4-evaluation-v5' and
                evaluation.RECOVERY['fresh_calibration_required'] is True,'lineage_fresh_calibration_protocol')
            seal=evaluation.h.load('lineage_binding_archive',source/SCRIPTS/'Seal-Server15Attempt.py')
            previous=DATA/'Seals'/evaluation.RECOVERY['previous_group_seal']/'pointer.archive.json'
            with redirect_stdout(io.StringIO()):seal.verify(SimpleNamespace(data_root=DATA,archive_id=evaluation.h.ARCHIVE,
                verify_pointer=previous,maximum_bytes=64*1024**3,maximum_files=1000000))
            negative=read(previous)
            need(negative['manifest']['sha256']==evaluation.RECOVERY['previous_group_manifest_sha256'] and
                negative['status']['analysis_complete'] is False,'lineage_previous_negative_archive_changed')
            cal_path=DATA/'Seals/p6-interrupted-calibration-d72d40bf-analysis-02/pointer.archive.json'
            cal=evaluation.h.verified_pointer(DATA,cal_path,seal,False)
            need(cal['manifest']['sha256']==evaluation.RECOVERY['historical_calibration_analysis_manifest_sha256'],
                 'lineage_previous_calibration_archive_changed')
            preserved_path=DATA/'Seals'/evaluation.RECOVERY['preserved_prefix_seal']/'pointer.archive.json'
            preserved=evaluation.h.verified_pointer(DATA,preserved_path,seal,False)
            preserved_result=read(DATA/preserved['attempt_relative']/'result.json')
            need(preserved['manifest']['sha256']==evaluation.RECOVERY['preserved_prefix_manifest_sha256'] and
                preserved_result['analysis_complete'] is True and preserved_result['classification_attested'] is False and
                preserved_result['failed_native_accepted'] is False and preserved_result['original_attempts_mutated'] is False,
                'lineage_interrupted_prefix_preservation_changed')
            proof=control._verify_control(DATA,source,root,seal,
                DATA/'Seals'/('native-group-control-'+root[:8]+'-analysis-01')/'pointer.archive.json',control_root_commit=root)
            pairs=[]
            for span in evaluation.SPANS:
                parent=f'p5-local-span{span}-full-0a8795fa-01';number='03' if span==25 else '01'
                pairs.append((DATA/'Seals'/parent/'pointer.archive.json',
                    DATA/'Seals'/(parent+'-analysis-'+number)/'pointer.archive.json'))
            files=evaluation.bind(source,source,root,DATA,
                DATA/'Seals'/('p6-shared-decoder-full-'+root[:8]+'-01')/'pointer.archive.json',pairs,
                DATA/'Seals/p5-all-spans-cold-full-0a8795fa-01-analysis-01/pointer.archive.json',
                CONTROL/'main-capacity-v1',output/'generated',ten_workers=True,control_root_commit=root)
            need(len(files)==57,'lineage_fifty_seven_runtime_files_required')
            forecast=concurrent_wall_forecast(seal)
            wall=apply_wall_forecast(evaluation,output/'generated',files,forecast)
            request=publication.prepare(source,root,output/'generated',output/'binding-publication-request.json')
            need(before==claims_snapshot(),'lineage_previous_claims_changed')
            result.update(analysis_complete=True,generated_files=57,training_outcomes=50,previous_claims_unchanged=before,
                control_admission=proof,publication_request_sha256=sha(output/'binding-publication-request.json'),
                publication_branch=request['branch'],runtime_sdk_not_built=True,scientific_matrix_complete=False)
            result.update(concurrent_wall_forecast=forecast,published_maximum_wall_seconds=wall)
        except Exception as error:result.update(error=str(error),traceback=traceback.format_exc())
        (output/'result.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode())
    print(json.dumps({k:result.get(k)for k in ('analysis_complete','generated_files','training_outcomes','error')}))
    return 0 if result['analysis_complete']else 1


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--control-root-commit',required=True)
    p.add_argument('--control-launch-sha256',required=True);p.add_argument('--output',type=Path,required=True)
    raise SystemExit(main(p.parse_args()))
