"""Bind P6 v3 only after its real rebuilt controls have closed successfully."""
from pathlib import Path
from contextlib import redirect_stdout
import hashlib
import io
import json
import os
import socket
import subprocess
import sys
import traceback
from types import SimpleNamespace

CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
ROOT='b5f0f2d82233f10bd79080eab5809b23013edf2c'
SOURCE=Path(r'C:\Projects\nmsdk-axone-sdks')/ROOT[:8]
OWNER=CONTROL/'json-evaluation-v3-control-01'
OUTPUT=CONTROL/'json-evaluation-v3-binding-02'


def need(value,reason):
    if not value:raise RuntimeError(reason)


def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def predecessor():
    owner=read(OWNER/'launch.json');state=read(OWNER/'state.json')
    need(owner['root_commit']==state['root_commit']==ROOT and owner['process_id']==state['process_id']==4648 and
        owner['process_creation_utc']=='2026-12-01T20:23:35.7133850Z','json_recovery_control_owner_changed')
    command="Get-CimInstance Win32_Process -Filter 'ProcessId=4648' | ForEach-Object { $_.CreationDate.ToUniversalTime().ToString('o') }"
    p=subprocess.run(['powershell.exe','-NoProfile','-Command',command],capture_output=True,check=True,
        creationflags=subprocess.CREATE_NO_WINDOW)
    need(p.stdout.decode().strip()!=owner['process_creation_utc'],'json_recovery_control_still_live')
    need(state['finished'] is True and all(state[k] is True for k in
        ('complete','build_complete','declaration_admission_complete','actual_ten_worker_control_complete')) and
        state['scientific_evaluation_started'] is False and state['new_training'] is False,
        'json_recovery_actual_controls_not_accepted')
    return owner,state


def claims_snapshot():
    folder=CONTROL/'all-span-local-evaluation-claims-v1';rows={}
    need(folder.is_dir() and not folder.is_symlink() and not folder.is_junction(),'json_recovery_previous_claim_registry')
    for path in folder.glob('*/claim.json'):
        need(not path.is_symlink() and not path.parent.is_symlink() and not path.parent.is_junction(),
            'json_recovery_previous_claim_alias')
        value=read(path)
        if value['primary_identity']['protocol_id']=='P6-all-spans-local-m4-evaluation-v2':
            rows[value['primary_identity']['condition_id']]={'path':str(path),'sha256':sha(path)}
    expected={'span25_'+state+'_'+method for state in ('uniform','hetero') for method in
        ('managed','teacher_plastic','teacher_frozen','activity_plastic','activity_frozen')}
    need(set(rows)==expected,'json_recovery_previous_ten_claims_not_retained')
    return rows


def main():
    sys.dont_write_bytecode=True
    need(socket.gethostname().upper()=='AQUA3060','server15_required')
    git_directory=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd')
    need((git_directory/'git.exe').is_file(),'json_recovery_validated_git_missing')
    os.environ['PATH']=str(git_directory)+os.pathsep+os.environ.get('PATH','')
    os.environ.update(GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',
        GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false',GIT_TERMINAL_PROMPT='0')
    owner,state=predecessor();need(not OUTPUT.exists(),'json_recovery_fresh_binding_output')
    previous=CONTROL/'json-evaluation-v3-binding-01'
    previous_result=read(previous/'result.json')
    need(previous_result['analysis_complete'] is False and previous_result['models_executed'] is False and
        '[WinError 2]' in previous_result['traceback'] and 'source_closure(compiled)' in previous_result['traceback'] and
        {p.name for p in previous.iterdir()}=={'result.json'},'json_recovery_known_prebinding_failure_required')
    sys.path.insert(0,str(SOURCE));sys.path.insert(0,str(SOURCE/'Scripts/StructTrain/AxoneTimeLearner'))
    import all_span_local_evaluation as evaluation
    import run_all_span_local_evaluation_pipeline as pipeline
    import local_evaluation_group_publication as publication
    from Scripts.StructTrain.AxoneTimeLearner import main_group_admission as control
    result=dict(kind='axone_json_evaluation_recovery_runtime_binding',schema_version=1,
        root_commit=ROOT,analysis_complete=False,models_executed=False,new_training=False,
        classification_evaluated=False,producer_sha256=sha(__file__),
        previous_binding_failure={'path':str(previous/'result.json'),'sha256':sha(previous/'result.json')})
    with pipeline.exclusive_dispatch(CONTROL/'local-evaluation-admission-worker.lock'):
        OUTPUT.mkdir()
        try:
            before=claims_snapshot()
            need(not(DATA/'Locks/native-worker.lock.group-active.json').exists(),'json_recovery_unclosed_native_group')
            need(evaluation.PROTOCOL=='P6-all-spans-local-m4-evaluation-v3','json_recovery_protocol')
            seal=evaluation.h.load('json_recovery_binding_seal',SOURCE/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py')
            old=DATA/'Seals'/evaluation.RECOVERY['previous_group_seal']/'pointer.archive.json'
            # The predecessor is deliberately negative. Verify its complete
            # archive without passing it to a positive scientific-parent gate.
            with redirect_stdout(io.StringIO()):
                seal.verify(SimpleNamespace(data_root=DATA,archive_id=evaluation.h.ARCHIVE,verify_pointer=old,
                    maximum_bytes=64*1024**3,maximum_files=1000000))
            pointer=read(old)
            need(pointer['manifest']['sha256']==evaluation.RECOVERY['previous_group_manifest_sha256'] and
                pointer['status']['analysis_complete'] is False,'json_recovery_previous_failure_changed')
            proof=control._verify_control(DATA,SOURCE,ROOT,seal,
                DATA/'Seals'/('native-group-control-'+ROOT[:8]+'-analysis-01')/'pointer.archive.json',control_root_commit=ROOT)
            pairs=[]
            for span in evaluation.SPANS:
                parent=f'p5-local-span{span}-full-0a8795fa-01';number='03' if span==25 else '01'
                pairs.append((DATA/'Seals'/parent/'pointer.archive.json',
                    DATA/'Seals'/(parent+'-analysis-'+number)/'pointer.archive.json'))
            files=evaluation.bind(SOURCE,SOURCE,ROOT,DATA,
                DATA/'Seals'/('p6-shared-decoder-full-'+ROOT[:8]+'-01')/'pointer.archive.json',pairs,
                DATA/'Seals/p5-all-spans-cold-full-0a8795fa-01-analysis-01/pointer.archive.json',
                CONTROL/'main-capacity-v1',OUTPUT/'generated',ten_workers=True,control_root_commit=ROOT)
            need(len(files)==57,'json_recovery_complete_bound_projection')
            request=publication.prepare(SOURCE,ROOT,OUTPUT/'generated',OUTPUT/'binding-publication-request.json')
            need(before==claims_snapshot(),'json_recovery_previous_claims_changed')
            result.update(analysis_complete=True,generated_files=57,training_outcomes=50,
                previous_claims_unchanged=before,control_admission=proof,
                publication_request_sha256=sha(OUTPUT/'binding-publication-request.json'),
                publication_branch=request['branch'],runtime_sdk_not_built=True,scientific_matrix_complete=False)
        except Exception as error:result.update(error=str(error),traceback=traceback.format_exc())
        (OUTPUT/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:result.get(k) for k in ('analysis_complete','generated_files','training_outcomes','models_executed','error')}))
    return 0 if result['analysis_complete'] else 1


if __name__=='__main__':raise SystemExit(main())
