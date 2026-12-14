"""Run four still unexecuted canonical P4 groups while retaining reader refusal.

No analysis verdict or heterogeneous admission is manufactured. The original
group zero, all permanent claims, and failed reader archives remain unchanged.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback

COMPILED='e050760b62cd60c53e6b5825ca2ebc2e5ec919af'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
SELF=SCRIPTS+'Run-Server15RemainingCanonicalNative.py'
REGISTRATION='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P4/reader-dependency-registration/e050760b-canonical-v1.json'
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--producer-root-commit',required=True);p.add_argument('--registration-bin-commit',required=True)
    a=p.parse_args();source=Path(r'C:\Projects\nmsdk-axone-sdks')/COMPILED[:8]
    sys.path[:0]=[str(source),str(source/SCRIPTS)]
    import run_main_group_batch as batch
    from Scripts.StructTrain.AxoneTimeLearner import main_native_group_state as native_group
    from Scripts.StructTrain.AxoneTimeLearner import main_physical_recovery as recovered
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    h=batch.h;h.need(socket.gethostname().upper()=='AQUA3060','server15_required')
    os.environ['PATH']=str(Path(GIT).parent)+os.pathsep+os.environ.get('PATH','')
    def published(repo,commit,name):return subprocess.check_output([GIT,'-C',str(repo),'show',commit+':'+name],creationflags=0x08000000)
    h.need(published(source,a.producer_root_commit,SELF)==Path(__file__).read_bytes(),'unpublished_canonical_continuation')
    registration_raw=published(source/'Bin',a.registration_bin_commit,REGISTRATION);registration=json.loads(registration_raw)
    h.need(registration['compiled_root_commit']==COMPILED and registration['models_executed_by_registration'] is False,
        'canonical_reader_registration_scope')
    dependency=registration['dependency'];name=dependency['workspace_path']
    code=(source/name).read_bytes();original=published(source,COMPILED,name)
    h.need(code==original and len(code)==dependency['bytes'] and h.sha(code)==dependency['sha256'],
        'canonical_payload_codec_changed')
    previous=h.read(DATA/'Experiments/main-group-matrix-e050760b-01/result.json')
    parent_job=h.read(DATA/'Experiments/pipeline-am-e050760b-014-01/reader-job/result.json')
    h.need(previous['finished'] is True and previous['analysis_complete'] is False and
        'reader-010' in previous['error'] and parent_job['all_processes_closed'] is True and
        parent_job['descendants_terminated'] is False,'closed_reader_refusal_required')
    groups=[g for g in batch.partitions(recovered.IDS) if g[0]=='canonical']
    h.need(len(groups)==5 and [g[1] for g in groups]==list(range(5)),'five_canonical_groups_required')
    seal=h.load('canonical_continuation_archive',source/SCRIPTS/'Seal-Server15Attempt.py')
    native_group.verify(DATA,DATA/'Seals/main-native-e050760b-c00-01/pointer.archive.json',seal,COMPILED,source)
    out=CONTROL/'p4-canonical-native-continuation-e050760b-01'
    h.need(not out.exists(),'fresh_canonical_continuation');out.mkdir()
    (out/'reader-dependency-registration.json').write_bytes(registration_raw)
    state=dict(kind='axone_canonical_native_continuation',schema_version=1,compiled_root_commit=COMPILED,
        producer_root_commit=a.producer_root_commit,registration_bin_commit=a.registration_bin_commit,
        original_group_zero_repeated=False,original_claims_released=False,finished=False,native_queue_complete=False,
        independent_training_audit_complete=False,heterogeneous_phase_started=False,groups=[])
    def save():(out/'state.json').write_bytes((json.dumps(state,indent=2)+'\n').encode())
    save()
    try:
        for label,ordinal,ids in groups[1:]:
            name='main-native-e050760b-c'+f'{ordinal:02d}-01';target=DATA/'Experiments'/name
            h.need(not target.exists() and not(DATA/'Seals'/name).exists(),'canonical_group_already_started_no_retry')
            state['current_group']=ordinal;state['condition_ids']=ids;save()
            worker=OwnedWorker(python=sys.executable,entry=source/SCRIPTS/'run_main_native_group.py',
                arguments=['--source-root',str(source),'--runtime',str(DATA/'Runtime/e050760b-execution-01'),
                    '--cache',r'C:\Projects\nmsdk-axone-builds\e050760b-release-01\CMakeCache.txt',
                    '--data-root',str(DATA),'--root-commit',COMPILED,'--output',str(target),'--condition-ids',*ids],
                output=DATA/'Reviews'/('p4-canonical-native-e050760b-c'+f'{ordinal:02d}-job-01'),
                memory_bytes=24*1024**3,maximum_processes=64,maximum_wall_seconds=172800)
            job=worker.wait()
            h.need(job['execution']=='completed' and job['returncode']==0 and job['all_processes_closed'] is True and
                job['descendants_terminated'] is False,'canonical_native_group_failure_no_retry')
            accepted=native_group.verify(DATA,DATA/'Seals'/name/'pointer.archive.json',seal,COMPILED,source)
            h.need(set(h.read(target/'result.json')['cases'])==set(ids),'canonical_group_members_changed')
            state['groups'].append(accepted);save()
        state['native_queue_complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save();print(json.dumps(state))
    return 0 if state['native_queue_complete'] else 1


if __name__=='__main__':raise SystemExit(main())
