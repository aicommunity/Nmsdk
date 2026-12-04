"""Prepare admission for exactly the seventy never-started P4 cases; no models."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import socket
import sys

SDK=Path(r'C:\Projects\nmsdk-axone-sdks\11b4de07')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CTL=Path(r'C:\Projects\nmsdk-axone-control')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--actor-root',required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if os.name!='nt' or socket.gethostname().upper()!='AQUA3060':raise RuntimeError('registered_p4_preparation_server15')
    sys.dont_write_bytecode=True;own=Path(__file__).parent
    sys.path[:0]=[str(own),str(SDK),str(SDK/'Scripts/StructTrain/AxoneTimeLearner')]
    import registered_capture_supervision as r
    os.environ['PATH']=str(Path(r.GIT).parent)+os.pathsep+os.environ.get('PATH','')
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.AxoneTimeLearner import main_training_claim as claims
    import run_main_group_batch as batch
    before=source_closure(SDK);r.need(before['root']['head']==r.COMPILED,'registered_p4_preparation_exact_sdk')
    previous=r.read(DATA/'Experiments/main-group-matrix-11b4de07-01/result.json')
    h12=r.read(DATA/'Experiments/main-native-11b4de07-h12-01/result.json')
    r.need(previous['finished'] is True and previous['training_matrix_complete'] is False and
        len(previous['cases'])==180 and previous.get('current_supervisor') is None and
        h12['all_owned_worker_jobs_closed'] is True and len(h12['cases'])==10,
        'registered_p4_preparation_original_terminal_inventory')
    groups=batch.partitions(canonical_complete=True)
    r.need(len(groups)==20 and [g[1] for g in groups]==list(range(20)), 'registered_p4_preparation_original_partitions')
    groups=groups[13:];ids=[v for _,_,values in groups for v in values]
    index=r.read(SDK/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P4/main-axone-training-index.json')
    claims_root=CTL/'main-training-primary-claims-v1';rows=[]
    r.need(len(ids)==len(set(ids))==70,'registered_p4_preparation_seventy_unique_conditions')
    for selected in ids:
        config=r.read(SDK/index['configurations'][selected]['workspace_path'])
        condition=r.read(SDK/config['source_condition_record']['workspace_path'])
        claim_key,_=claims.identity(condition,config['receiver_reference']['archive_sha256'])
        attempt=f'am-11b4de07-{list(index["configurations"]).index(selected):03d}-01'
        r.need(not (claims_root/claim_key).exists() and not (DATA/'NativeChecks'/attempt).exists() and
            not (DATA/'Seals'/attempt).exists() and not (DATA/'Experiments'/('dispatch-'+attempt)).exists(),
            'registered_p4_preparation_existing_primary_no_retry:'+selected)
        rows.append(dict(condition_id=selected,attempt_id=attempt,configuration=index['configurations'][selected],
            selected_test_id='P4Main/AxoneMainStudy.TrainAndExportDeclaredCondition/'+selected))
    out=a.output.resolve();r.need(out.is_relative_to(CTL) and not out.exists(),'registered_p4_preparation_fresh_output');out.mkdir()
    profile=dict(kind='axone_registered_capture_supervision_profile',schema_version=1,
        compiled_root_commit=r.COMPILED,compiled_source_root=str(SDK),supervision_root_commit=r.SUPERVISION,
        source_export=str(CTL/'registered-capture-supervision-192-source-01'/r.PACKAGE),
        actor_root_commit=a.actor_root,backend_sha256=r.BACKEND,primary_training_retry_authorized=False,
        allowed_test_ids=[v['selected_test_id'] for v in rows],
        single_qualification_pointer=str(DATA/'Seals/capture-backend-m4-single-191-02-analysis-01/pointer.archive.json'),
        parallel_qualification_pointer=str(DATA/'Seals/capture-backend-m4-group-191-analysis-01/pointer.archive.json'))
    profile_path=out/'profile.json';profile_path.write_text(json.dumps(profile,indent=2)+'\n')
    seal=batch.h.load('registered_p4_preparation_archive',own/'Seal-Server15Attempt.py')
    proof=r.admit(profile_path,source=SDK,protocol=SDK/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P4-main-axone-training-v3.json',
        selected_test_id=rows[0]['selected_test_id'],data=DATA,seal=seal)
    proof.recheck();r.need(source_closure(SDK)==before,'registered_p4_preparation_source_changed')
    result=dict(kind='axone_registered_p4_supervision_preparation',schema_version=1,analysis_complete=True,
        actor_root_commit=a.actor_root,compiled_root_commit=r.COMPILED,models_executed=False,
        unstarted_conditions=70,previous_training_repeated=False,scientific_matrix_execution_authorized=False,
        groups=[dict(ordinal=i,condition_ids=values) for _,i,values in groups],cases=rows,
        profile=dict(path=str(profile_path),**r.record(profile_path)),admission=proof.registration)
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('groups','cases','admission')}));return 0


if __name__=='__main__':raise SystemExit(main())
