"""Generate a reproducible finite recovery plan from ten sealed no-start gates."""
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

DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\11b4de07')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--actor-root',required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if os.name!='nt' or socket.gethostname().upper()!='AQUA3060':raise RuntimeError('prestart_preparation_server15')
    sys.dont_write_bytecode=True;sys.path[:0]=[str(Path(__file__).parent),str(SDK),str(SDK/'Scripts/StructTrain/AxoneTimeLearner')]
    import prestart_training_recovery as r
    from Scripts.StructTrain.AxoneTimeLearner import main_training_claim as claims
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    os.environ['PATH']=str(Path(r.GIT).parent)+os.pathsep+os.environ.get('PATH','')
    before=source_closure(SDK);r.need(before['root']['head']==r.ROOT,'preparation_exact_sdk')
    spec=importlib.util.spec_from_file_location('prestart_preparation_archive',Path(__file__).parent/'Seal-Server15Attempt.py')
    seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
    index=r.read(SDK/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P4/main-axone-training-index.json')
    plan=dict(kind='axone_p4_prestart_recovery_plan',schema_version=1,compiled_root_commit=r.ROOT,
        archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',runtime_execution_allowed=True,
        source_failure='isolated_python_auxiliary_import_before_cpp',maximum_successor_attempts=1,
        previous_training_may_be_repeated=False,original_claims_may_be_deleted=False,
        source_commit_change_releases_claim=False,actual_recovery_execution_performed=False,
        original_group_pointer=r.record(DATA/'Seals/main-native-11b4de07-h13-01/pointer.archive.json'),
        original_group_owned_job=r.record(DATA/'Reviews/main-native-11b4de07-h13-01-registered-192-job-01/result.json'),
        original_gate_source=r.record(r.CTL/'registered-p4-supervision-192-04/source/Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py'),cases={})
    for selected,attempt in r.IDS.items():
        config=r.read(SDK/index['configurations'][selected]['workspace_path'])
        condition=r.read(SDK/config['source_condition_record']['workspace_path'])
        pointer=DATA/'Seals'/attempt/'pointer.archive.json'
        with contextlib.redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=DATA,
            archive_id=plan['archive_id'],verify_pointer=pointer,maximum_bytes=16*1024**3,maximum_files=30000))
        native=DATA/r.read(pointer)['attempt_relative']
        r.original_status(r.read(native/'result.json'),r.read(pointer)['status'],has_native_directory=(native/'native-gate').exists())
        claim=claims.existing(r.CTL/'main-training-primary-claims-v1',condition,config['receiver_reference']['archive_sha256'],attempt)
        successor=r.successor(attempt)
        for path in (DATA/'NativeChecks'/successor,DATA/'Seals'/successor,DATA/'Runtime'/('p4-'+successor[3:]),
            DATA/'Experiments'/('dispatch-'+successor),DATA/'Reservations/MainDisk'/(successor+'.json')):
            r.need(not path.exists(),'preparation_successor_already_exists')
        plan['cases'][selected]=dict(original_attempt_id=attempt,successor_attempt_id=successor,
            original_native_pointer=r.record(pointer),original_primary_claim=r.record(claim),
            original_condition=index['configurations'][selected],source_condition_record=config['source_condition_record'])
    out=a.output.resolve();r.need(out.is_relative_to(r.CTL) and not out.exists(),'preparation_fresh_output');out.mkdir()
    profile=r.read(r.CTL/'registered-p4-supervision-192-05/profile.json');profile['actor_root_commit']=a.actor_root
    (out/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');(out/'profile.json').write_text(json.dumps(profile,indent=2)+'\n')
    r.need(source_closure(SDK)==before,'preparation_sdk_changed')
    result=dict(kind='axone_p4_prestart_recovery_preparation',schema_version=1,analysis_complete=True,
        cases=10,models_executed=False,primary_claims_released=False,actor_root_commit=a.actor_root,
        plan=r.record(out/'plan.json'),profile=r.record(out/'profile.json'),
        scope='Published plan and real source tests are still required before successor execution.')
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result));return 0


if __name__=='__main__':raise SystemExit(main())
