"""Bounded preparation of existing 50/100/200ms parents; never invokes Native."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
HERE=C/'p8-postcal611-source-01'
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OUT=D/'Reviews/p8-postcal611-preparation-01'
sys.path[:0]=[str(HERE),str(C),str(C/'p8-peer604-source-01'),str(SDK)]
def save(path,value):
    with Path(path).open('x',encoding='utf-8') as stream:json.dump(value,stream,indent=2,allow_nan=False)
def worker():
    result=dict(complete=False,models_executed=False,new_reservations_created=False,Native_executed=False,Train_reexecuted=False,Cal_reexecuted=False,independent_Test_executed=False)
    try:
        inventory=json.loads((HERE/'source-files.json').read_bytes())
        for row in inventory['files']:
            raw=(HERE/row['name']).read_bytes()
            if len(raw)!=row['bytes'] or hashlib.sha256(raw).hexdigest()!=row['sha256']:raise ValueError('preparation_source_byte_mismatch')
        import p8_postcal_phase_preparation as prep
        policy=json.loads((HERE/'protocol.json').read_bytes());summaries=[]
        for scope in policy['cases']:
            faults=[]
            for label in ('reader_hash','reader_root'):
                changed=copy.deepcopy(scope)
                if label=='reader_hash':changed['reader_proof']['sha256']='0'*64
                else:changed['reader_root']='0'*40
                try:prep.prepare(changed,D,HERE/'inputs')
                except ValueError:faults.append(label)
                else:raise ValueError('invalid_parent_scope_accepted_'+label)
            packet,summary=prep.prepare(scope,D,HERE/'inputs')
            case=OUT/str(scope['span_ms']);case.mkdir(exist_ok=False)
            with (case/'evaluation-phase-packet.jsonl').open('xb') as stream:stream.write(packet)
            summary.update(packet=dict(path=str(case/'evaluation-phase-packet.jsonl'),bytes=len(packet),sha256=hashlib.sha256(packet).hexdigest()),negative_controls_rejected=faults)
            save(case/'preparation.json',summary);summaries.append(summary)
        result.update(complete=True,cases=summaries,scientific_evaluation_attested=False,full_P8_accepted=False)
    except Exception:result['error']=traceback.format_exc()
    save(OUT/'verification.json',result)
    return 0 if result['complete'] else 1
if __name__=='__main__':
    if sys.argv[1:]==['--worker']:raise SystemExit(worker())
    OUT.mkdir(exist_ok=False)
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    import bounded_windows_job_membership as bounded
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=OUT/'owned-job',memory_bytes=1024**3,maximum_processes=16,maximum_wall_seconds=600) as job:
        bounded.install(job);closed=job.wait()
    save(OUT/'owner.json',closed)
    raise SystemExit(0 if closed['returncode']==0 and closed['all_processes_closed'] else 1)